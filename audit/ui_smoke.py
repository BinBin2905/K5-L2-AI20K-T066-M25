"""Optional Chrome check. Run from the repo root with Python Playwright and frontend npm ci."""
import argparse
import csv
import json
import secrets
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path

import httpx
from contextlib import ExitStack


from dynamic_smoke import local_stack, practice_pair
from sources_smoke import start


def check(page, base, env, client, registry=False):
    from playwright.sync_api import expect
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" and
            not msg.text.startswith("Failed to load resource:") else None)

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
    for i, kind in enumerate(("images", "gt")):
        page.locator('input[accept=".zip"]').nth(i).set_input_files(Path(env["WORKSPACE"]).parent / f"person-{kind}.zip")
    with page.expect_response(lambda r: r.url.endswith("/uploads/pair") and r.request.method == "POST") as upload:
        button("Tải lên").click()
    assert upload.value.ok
    print("PASS upload pair and worker unavailable")

    dialogs = []
    def confirm(dialog):
        dialogs.append(dialog.message)
        dialog.accept()
    page.on("dialog", confirm)
    def benchmark():
        with page.expect_response(lambda r: r.url.endswith("/jobs") and r.request.method == "POST") as response:
            button("Chạy benchmark").click()
        job = response.value.json()["jobs"][0]["job_id"]
        for _ in range(180):
            state = client.get("/jobs/" + job).raise_for_status().json()
            if state["status"] == "done":
                return client.get(f"/jobs/{job}/result").raise_for_status().json()["summary"]
            assert state["status"] not in ("failed", "cancelled"), state.get("error")
            time.sleep(.5)
        raise TimeoutError(job)

    yolo = env.get("M25_YOLO_WEIGHTS")
    if yolo:
        from ultralytics.utils import ASSETS
        page.goto(base + "/library")
        page.locator('input[accept*=".jpg"]').set_input_files(ASSETS / "bus.jpg")
        with page.expect_response(lambda r: r.url.endswith("/uploads") and r.request.method == "POST") as upload:
            button("Tải lên").click()
        assert upload.value.ok
        page.goto(base + "/library?tab=models")
        page.locator('input[accept*=".pt"]').set_input_files(yolo)
        with page.expect_response(lambda r: r.url.endswith("/models") and r.request.method == "POST") as model:
            button("Tải lên").click()
        assert model.value.ok
        row = page.get_by_role("row").filter(has_text=Path(yolo).name)
        row.get_by_role("link", name="Mở Benchmark").click()
        expect(page.locator("label").filter(has_text=Path(yolo).name).get_by_role("checkbox")).to_be_checked()
        page.locator("button.dataset").filter(has_text="bus.jpg").click()
        native = benchmark()
        assert native["detection_counts"]["num_pred"] > 0 and native["mAP"] is None
        print("PASS native YOLO", native["actual_device"], native["detection_counts"]["num_pred"])

    page.goto(base + "/library?tab=api")
    button("Mở hướng dẫn").click()
    expect(page.get_by_text("Hướng dẫn nhanh · Custom API")).to_be_visible()
    page.keyboard.press("Escape")
    page.locator('input[type=url]').fill("https://unapproved.invalid")
    button("Kiểm tra và thêm").click()
    expect(page.get_by_text("Dừng tại Kiểm tra API")).to_be_visible()
    page.locator('input[type=url]').fill(env["M25_APPROVED_APIS"].split("=", 1)[1])
    with page.expect_response("**/models/connect-api") as connected:
        button("Kiểm tra và thêm").click()
    assert connected.value.ok, (connected.value.status, connected.value.json().get("error"), connected.value.json().get("message"))
    expect(page.get_by_role("status").filter(has_text="Đã lưu")).to_be_visible()
    button("Sửa API").click()
    expect(page.locator('input[type=url]')).to_have_value(env["M25_APPROVED_APIS"].split("=", 1)[1])
    button("Hủy sửa").click()
    expect(page.locator('input[type=url]')).to_have_value("")
    button("Sửa API").click()
    page.get_by_role("textbox", name="Tên hiển thị", exact=True).fill("API thử")
    button("Kiểm tra và lưu").click()
    expect(page.get_by_role("strong").filter(has_text="API thử")).to_be_visible()
    page.set_viewport_size({"width":390, "height":850})
    assert page.evaluate("document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth")
    page.set_viewport_size({"width":1366, "height":850})
    page.get_by_role("link", name="Mở Benchmark", exact=True).click()
    for key, label, value in [
        ("conf_threshold", "Confidence Threshold", "0.25"),
        ("eval_conf", "Min Confidence (mAP)", "0.001"),
        ("iou_threshold", "NMS IoU Threshold", "0.7"),
        ("correction_iou", "Matching IoU Threshold", "0.5"),
    ]:
        field = page.get_by_role("spinbutton", name=label, exact=True)
        expect(field).to_have_attribute("name", key)
        expect(field).to_have_value(value)
        expect(page.get_by_text(key, exact=True)).to_be_visible()
    page.locator("button.dataset").filter(has_text="bus.jpg" if yolo else "person-images.zip").click()
    summary = benchmark()
    assert summary["request_latency"]["fps"] > 0
    if yolo:
        assert summary["detection_counts"]["num_pred"] > 0 and summary["mAP"] is None
    else:
        assert summary["processed_images"] == 2 and summary["mAP"] == 1
    assert "API thử" in dialogs[-1] and env["M25_APPROVED_APIS"].split("=", 1)[1] in dialogs[-1]
    print("PASS Custom API benchmark", summary["request_latency"]["mean_ms"], "ms")

    page.goto(base + "/library?tab=docker")
    demo = env.get("M25_DEMO_MODE") == "1"
    if not demo:
        login("SUBMIT")
    source = page.get_by_role("combobox", name="Nguồn")
    if registry:
        button("Điền mẫu bị từ chối").click()
        button("Tải và kiểm tra").click()
        expect(page.get_by_text("Dừng tại Image ID")).to_be_visible(timeout=60000)
        expect(button("Duyệt mẫu")).to_have_count(0)
        button("Sửa image").click()
        page.get_by_label("Image reference", exact=False).first.fill("127.0.0.1:15000/m25/person:v1")
        page.get_by_label("Tên image").fill("Local Demo")
        button("Lưu và kiểm tra lại").click()
    else:
        source.select_option("demo")
        page.get_by_label("Tên image").fill("Local Demo")
        button("Kiểm thử mẫu").click()
    expect(page.get_by_text("Chờ duyệt", exact=True).first).to_be_visible(timeout=20000)
    button("Sửa image").click()
    expect(source).to_be_disabled()
    page.get_by_label("Tên image").fill("Bỏ thay đổi")
    button("Hủy sửa").click()
    expect(page.get_by_label("Tên image")).to_have_value("")
    button("Sửa image").click()
    expect(page.get_by_label("Tên image")).to_have_value("Local Demo")
    page.get_by_label("Tên image").fill("Demo đã sửa")
    button("Lưu và kiểm tra lại").click()
    expect(page.get_by_role("article").get_by_text("Demo đã sửa", exact=True)).to_be_visible()
    expect(page.get_by_text("Chờ duyệt", exact=True).first).to_be_visible(timeout=20000)
    print("PASS edit API and fixture")
    if not demo:
        button("Đổi khóa").click()
        login("REVIEW")
    report = page.get_by_role("article").locator("details")
    report.locator("summary").click()
    expect(report).to_contain_text("person")
    if env.get("M25_FIXTURE_IMAGE"):
        expect(report).to_contain_text(env["M25_FIXTURE_IMAGE"].removeprefix("sha256:"))
    button("Duyệt mẫu").click()
    page.get_by_role("link", name="Mở Benchmark", exact=True).click()
    page.locator("button.dataset").filter(has_text="person-images.zip").click()
    if yolo:
        page.get_by_text(Path(yolo).stem, exact=True).click()
        page.get_by_text("API thử", exact=True).click()
    if demo:
        expect(page.get_by_text("Docker Images · Demo local", exact=True).first).to_be_visible()
        expect(page.get_by_label("Khóa người gửi · chạy mẫu nội bộ")).to_have_count(0)
    else:
        expect(button("Chạy benchmark")).to_be_disabled()
        page.get_by_label("Khóa người gửi · chạy mẫu nội bộ").fill(env["M25_SUBMIT_KEY"])
    with page.expect_response(lambda r: r.url.endswith("/jobs") and r.request.method == "POST") as response:
        button("Chạy benchmark").click()
    assert response.value.status == 202
    jobs = response.value.json()["jobs"]
    assert len(jobs) == (3 if yolo else 1)
    job = jobs[0]["job_id"]
    expect(page.get_by_text("Runtime · Đã thu hồi").first).to_be_visible(timeout=45000)
    export_metrics = button("Tải CSV tất cả chỉ số")
    expect(export_metrics).to_be_visible(timeout=90000)
    with page.expect_download() as download:
        export_metrics.click()
    with download.value.path().open(encoding="utf-8-sig", newline="") as stream:
        assert {row["Job ID"] for row in csv.DictReader(stream)} == {j["job_id"] for j in jobs}
    print("PASS metrics CSV", len(jobs), "jobs")
    result = client.get(f"/jobs/{job}/result").raise_for_status().json()["summary"]
    assert result["mAP"] == 1 and result["request_latency"]["fps"] > 0
    assert result["actual_device"] == ("docker" if env.get("M25_FIXTURE_IMAGE") else "simulation")
    print("PASS approved benchmark and release", result["actual_device"], "registry" if registry else "fixture")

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
    page.goto(base + "/library?tab=api")
    button("Xóa API").click()
    expect(button("Xóa API")).to_have_count(0)
    page.goto(base + "/library?tab=docker")
    if not demo:
        login("REVIEW")
    button("Thu hồi").click()
    expect(page.get_by_role("link", name="Mở Benchmark", exact=True)).to_have_count(0)
    button("Xóa image").click()
    expect(button("Xóa image")).to_have_count(0)
    print("PASS library deletes")
    page.goto(base + "/reports?tab=jobs")
    with page.expect_download() as download:
        button("Tải CSV trang này").click()
    with download.value.path().open(encoding="utf-8-sig", newline="") as stream:
        assert job in {row["Job ID"] for row in csv.DictReader(stream)}
    page.goto(base + "/logs")
    expect(page.get_by_role("heading", name="Nhật ký hệ thống")).to_be_visible()
    page.goto(base + "/library?tab=docker")
    print("PASS history CSV after source deletion and logs")
    if demo:
        # Only the browser response is simulated. Registry trust is tested in test_simulation.py.
        page.route("**/image-submissions/availability", lambda r: r.fulfill(json={"mode":"docker", "demo":True}))
        page.reload()
        page.get_by_label("Tên image").fill("Registry")
        ref = page.get_by_label("Image reference", exact=False).first
        ref.fill("ghcr.io/team/model")
        button("Tải và kiểm tra").click()
        expect(page.get_by_text("Image reference cần", exact=False)).to_be_visible()
        item = dict(id="a"*16, name="Registry", version="1.0", reference="ghcr.io/team/model:v1",
                    fixture=True, docker=True, classes={}, report="Image ID chưa được tin cậy.",
                    state="rejected", history=["received", "pulling", "inspecting", "verifying", "rejected"])
        page.route("**/image-submissions/registry", lambda r: r.fulfill(status=202, json=item))
        page.route("**/image-submissions", lambda r: r.fulfill(json={"role":"demo","items":[item]}))
        ref.fill(item["reference"])
        button("Tải và kiểm tra").click()
        expect(page.get_by_text("Dừng tại Image ID")).to_be_visible()
        expect(page.get_by_role("list", name="Docker Registry").get_by_role("listitem")).to_have_count(7)
        expect(page.get_by_role("link", name="Mở Benchmark", exact=True)).to_have_count(0)
        button("Sửa image").click()
        expect(ref).to_have_value(item["reference"])
        ref.fill("ghcr.io/team/model:v2")
        def update(route):
            assert route.request.method == "PUT"
            item.update(route.request.post_data_json)
            route.fulfill(status=202, json=item)
        page.route("**/image-submissions/" + item["id"], update)
        button("Lưu và kiểm tra lại").click()
        expect(page.get_by_text("ghcr.io/team/model:v2", exact=False)).to_be_visible()
        page.set_viewport_size({"width":390, "height":850})
        assert page.evaluate("document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth")
        print("PASS simulated Registry rejection and 7 steps")
    for width in (1366, 390):
        page.set_viewport_size({"width": width, "height": 850})
        page.goto(base + "/docs")
        for label, count in (("Tổng quan hệ thống", 6), ("Chức năng chính", 8),
                             ("Custom API", 8), ("Docker Registry", 8)):
            page.get_by_role("tab", name=label, exact=True).click()
            steps = page.get_by_role("list", name="Các bước xử lý").get_by_role("button")
            expect(steps).to_have_count(count)
            steps.last.press("Enter")
            expect(button("Tiếp")).to_be_disabled()
            button("Trước").click()
            expect(steps.nth(count - 2)).to_have_attribute("aria-pressed", "true")
            page.reload()
            expect(steps.nth(count - 2)).to_have_attribute("aria-pressed", "true")
            assert page.evaluate("document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth")
    print("PASS docs desktop/mobile")
    assert not errors, errors
    print("PASS review across images, TXT download and retry")


def practice(base, endpoint, env):
    print(f"Web   {base}/library\nAPI   {endpoint}")
    print("Image", env.get("M25_FIXTURE_IMAGE") or "simulation")
    print("Gõ submit hoặc review để chép khóa tạm vào clipboard. Gõ quit để xóa phiên.")
    while (role := input("> ").strip().lower()) != "quit":
        if role in ("submit", "review"):
            subprocess.run(["clip.exe"], input=env[f"M25_{role.upper()}_KEY"].encode("utf-16le"), check=True)
            print("Đã chép khóa", role)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--practice", action="store_true")
    parser.add_argument("--docker", action="store_true", help="Build the trusted fixture locally")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--registry", action="store_true", help="Test both local Registry demo references")
    args = parser.parse_args()
    if args.registry and (not args.demo or not args.docker or args.practice):
        parser.error("--registry requires --demo --docker without --practice")
    os.environ["M25_DEMO_MODE"] = "1" if args.demo else "0"
    if args.docker:
        os.environ["M25_FIXTURE_IMAGE"] = subprocess.check_output(
            ["docker", "build", "--provenance=false", "-q", "examples/custom_model_api"], text=True).strip()
    else:
        os.environ["M25_FIXTURE_IMAGE"] = ""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = os.environ["FRONTEND_URL"] = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as root, ExitStack() as stack:
        token = secrets.token_hex()
        yolo = os.getenv("M25_YOLO_WEIGHTS")
        factory = "yolo" if yolo else "server"
        endpoint = start(stack, dict(os.environ, M25_DEMO_TOKEN=token), "-m", "uvicorn",
                         f"examples.custom_model_api.{factory}:create_app", "--factory",
                         "--host", "127.0.0.1", headers={"Authorization": "Bearer " + token})
        if yolo:
            from ultralytics.utils import ASSETS
            result = httpx.post(endpoint + "/predict", headers={"Authorization": "Bearer " + token},
                                files={"image": ("bus.jpg", (ASSETS / "bus.jpg").read_bytes())},
                                data={"conf": .25, "iou": .45}, timeout=60).raise_for_status().json()
            assert result["predictions"]
            print("PASS YOLO person", len(result["predictions"]))
        os.environ["M25_APPROVED_APIS"] = "demo=" + endpoint
        os.environ["M25_API_TOKENS"] = json.dumps({endpoint: token})
        client, env = local_stack(stack, root)
        for kind, data in practice_pair().items():
            (Path(root) / f"person-{kind}.zip").write_bytes(data)
        if args.practice:
            print("Dữ liệu tạm", root)
        vite = subprocess.Popen(
            ["node", "node_modules/vite/bin/vite.js", "--strictPort"],
            cwd="frontend", stdin=subprocess.PIPE,
            env=dict(os.environ, M25_API_TOKENS="", VITE_API_URL=str(client.base_url)))
        stack.callback(vite.wait, 10)
        stack.callback(vite.terminate)
        with httpx.Client(trust_env=False) as probe:
            for _ in range(100):
                assert vite.poll() is None, "Vite stopped"
                try:
                    if probe.get(base).is_success:
                        break
                except (httpx.ConnectError, httpx.ConnectTimeout):
                    time.sleep(.1)
            else:
                raise TimeoutError(base)
        if args.practice:
            practice(base, endpoint, env)
            raise SystemExit
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            check(browser.new_page(), base, env, client, args.registry)
            browser.close()
