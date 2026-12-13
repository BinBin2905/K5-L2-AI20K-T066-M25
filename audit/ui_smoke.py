"""Optional Chrome check. Run from the repo root with Python Playwright and frontend npm ci."""
import io
import os
import socket
import subprocess
import tempfile
import time

import httpx
from contextlib import ExitStack

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from dynamic_smoke import local_stack
from sandbox_smoke import archive


def check(page, base, env):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def login(role):
        page.locator("input[type=password]").fill(env[f"M25_{role}_KEY"])
        button("Mở danh sách").click()

    page.route("**/health", lambda r: r.fulfill(status=503, json={"error": "sandbox_unavailable"}))
    page.goto(base + "/invalid")
    expect(page).to_have_url(base + "/")
    expect(page.get_by_text("Sandbox ngoại tuyến")).to_be_visible()
    page.unroute("**/health")

    page.goto(base + "/library")
    page.get_by_text("Kèm GT", exact=True).first.click()
    image = io.BytesIO()
    Image.new("RGB", (100, 100), "white").save(image, "PNG")
    pairs = [("sample", image.getvalue()), ("two", image.getvalue())]
    files = [
        archive((name + ".png", data) for name, data in pairs),
        archive([("classes.txt", "person")] + [(name + ".txt", "0 .5 .5 .8 .6") for name, _ in pairs]),
    ]
    for i, data in enumerate(files):
        page.locator('input[accept=".zip"]').nth(i).set_input_files(
            {"name": f"data{i}.zip", "mimeType": "application/zip", "buffer": data})
    with page.expect_response(lambda r: r.url.endswith("/uploads/pair") and r.request.method == "POST") as upload:
        button("Tải lên").click()
    assert upload.value.ok
    print("PASS upload pair and worker unavailable")

    page.goto(base + "/library?tab=docker")
    login("SUBMIT")
    page.get_by_label("Tên image").fill("Local Demo")
    button("Kiểm thử mẫu").click()
    expect(page.get_by_text("Chờ duyệt", exact=True).first).to_be_visible(timeout=20000)
    button("Đổi khóa").click()
    login("REVIEW")
    button("Duyệt mẫu").click()
    page.get_by_text("Mở Benchmark", exact=True).click()
    page.locator("button.dataset").first.click()
    page.get_by_text("Local Demo · 1.0 (mô phỏng)", exact=True).first.click()
    page.get_by_label("Khóa người gửi · chạy mẫu mô phỏng").fill(env["M25_SUBMIT_KEY"])
    page.on("dialog", lambda d: d.accept())
    with page.expect_response(lambda r: r.url.endswith("/jobs") and r.request.method == "POST") as response:
        button("Chạy benchmark").click()
    assert response.value.status == 202
    job = response.value.json()["jobs"][0]["job_id"]
    expect(page.get_by_text("Runtime mô phỏng · Đã thu hồi").first).to_be_visible(timeout=45000)
    print("PASS approved fixture, benchmark and release")

    url = base + "/workspace?job=" + job
    page.goto(url)
    button("Reject").click()
    page.get_by_text("two.png", exact=True).first.click()
    expect(page.get_by_text("pending", exact=True)).to_be_visible()
    page.get_by_text("sample.png", exact=True).first.click()
    expect(page.get_by_text("rejected", exact=True)).to_be_visible()
    button("Chỉnh nhãn").click()
    expect(page.locator("canvas").first).to_be_visible()
    export = button("Tải YOLO .txt")
    for keep in (False, True):
        if keep:
            button("Accept").click()
        with page.expect_download() as download:
            export.click()
        rows = download.value.path().read_text().splitlines()
        assert len(rows) == int(keep)
    path = "**/jobs/*/files/*txt"
    page.route(path, lambda r: r.fulfill(status=500))
    page.goto(url)
    expect(button("Thử lại")).to_be_visible()
    expect(export).to_be_disabled()
    page.unroute(path)
    button("Thử lại").click()
    expect(export).to_be_enabled()
    assert not errors, errors
    print("PASS review across images, TXT download and retry")


if __name__ == "__main__":
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = os.environ["FRONTEND_URL"] = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as root, ExitStack() as stack:
        client, env = local_stack(stack, root)
        vite = subprocess.Popen(
            ["node", "node_modules/vite/bin/vite.js", "--strictPort"],
            cwd="frontend", env=dict(os.environ, VITE_API_URL=str(client.base_url)))
        stack.callback(vite.wait, 10)
        stack.callback(vite.terminate)
        with httpx.Client(trust_env=False) as probe:
            for _ in range(100):
                assert vite.poll() is None, "Vite stopped"
                try:
                    if probe.get(base).is_success:
                        break
                except httpx.ConnectError:
                    time.sleep(.1)
            else:
                raise TimeoutError(base)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            check(browser.new_page(), base, env)
            browser.close()
