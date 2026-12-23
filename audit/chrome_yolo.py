"""Exercise an existing local demo stack in Chrome. Keeps the added dataset, model and jobs."""
import argparse
import csv
import json
import re
import zipfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def exercise(page, base, digest, out):
    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def post(path):
        return page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/api/" + path))

    def download(name, file):
        with page.expect_download() as transfer:
            button(name).click()
        transfer.value.save_as(out / file)
        return (out / file).read_text(encoding="utf-8-sig")

    page.goto(base + "/library")
    images = sorted(Path("images").glob("*.jpg"))
    assert images
    pair = out / "pair.json"
    if not pair.exists():
        page.get_by_text("Kèm GT", exact=True).first.click()
        page.locator('select:visible').filter(has=page.locator('option[value="datasetninja"]')).select_option("datasetninja")
        for index, kind in enumerate(("images", "gt")):
            path = out / f"YOLO26n-{kind}.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                for photo in images:
                    src = photo if kind == "images" else Path("gt") / (photo.name + ".json")
                    z.write(src, src.name)
            page.locator('input[accept=".zip"]').nth(index).set_input_files(path)
        with post("uploads/pair") as upload:
            button("Tải lên").click()
        assert upload.value.ok, upload.value.status
        pair.write_text(upload.value.text(), encoding="utf8")
    dataset = json.loads(pair.read_text(encoding="utf8"))["images"]
    assert dataset["num_files"] == len(images)
    print("PASS dataset", dataset["upload_id"], len(images))
    page.get_by_role("tab", name="Mô hình", exact=True).click()
    native = page.get_by_role("row").filter(has_text="yolo26n.pt")
    expect(native).to_be_visible()
    page.get_by_role("tab", name="Custom API", exact=True).click()
    api = page.locator("div.flex").filter(has=page.get_by_text("yolo-person", exact=True)).filter(
        has=button("Kiểm tra kết nối")).last
    expect(api).to_contain_text("http://127.0.0.1:19100")
    api.get_by_role("button", name="Kiểm tra kết nối").click()
    expect(page.get_by_role("status").filter(has_text="yolo-person.api")).to_contain_text("person")
    print("PASS API health and classes")
    page.get_by_role("tab", name="Docker Images", exact=True).click()
    expect(button("Điền YOLO26n")).to_be_visible()
    card = page.get_by_role("article").filter(has_text="127.0.0.1:15000/m25/yolo26n:v1")
    if not card.count():
        button("Điền YOLO26n").click()
        with post("image-submissions/registry") as submitted:
            button("Tải và kiểm tra").click()
        assert submitted.value.ok, submitted.value.status
    link = card.get_by_role("link", name="Mở Benchmark")
    approve = card.get_by_role("button", name="Duyệt mẫu")
    expect(link.or_(approve)).to_be_visible(timeout=120000)
    card.locator("summary").click()
    expect(card.locator("details")).to_contain_text(digest.removeprefix("sha256:"))
    expect(card.locator("details")).to_contain_text("person")
    if approve.is_visible():
        approve.click()
    link.click()
    print("PASS registry digest and approval")
    record = out / "group.json"
    if not record.exists():
        page.locator("button.dataset").filter(has_text=dataset["upload_id"]).click()
        field = page.get_by_placeholder("Để trống để chọn tất cả")
        field.fill("person")
        field.press("Enter")
        for name in ("yolo26n", "yolo-person"):
            page.get_by_text(name, exact=True).click()
        for name in ("yolo26n.pt", "yolo-person.api"):
            expect(page.get_by_label(name + ": person", exact=True)).to_have_value("0", timeout=60000)
        expect(page.locator("select[aria-label$=': person']")).to_have_count(3)

        def consent(dialog):
            if dataset["upload_id"] in dialog.message and "http://127.0.0.1:19100" in dialog.message:
                dialog.accept()
            else:
                dialog.dismiss()
        page.once("dialog", consent)
        with post("jobs") as created:
            button("Chạy benchmark").click()
        assert created.value.status == 202, created.value.status
        record.write_text(created.value.text(), encoding="utf8")
    group = json.loads(record.read_text(encoding="utf8"))
    ids = [job["job_id"] for job in group["jobs"]]
    assert len(ids) == 3
    print("GROUP", group["group_id"], ids)
    page.goto(base + "/benchmark?group=" + group["group_id"])
    expect(button("Tải CSV tất cả chỉ số")).to_be_visible(timeout=240000)
    expect(page.get_by_text("Runtime · Đã thu hồi").first).to_be_visible()
    page.screenshot(path=out / "benchmark.png", full_page=True)
    rows = download("Tải CSV tất cả chỉ số", "metrics.csv")
    assert {r["Job ID"] for r in csv.DictReader(rows.splitlines())} == set(ids)
    page.goto(base + "/reports?tab=jobs")
    for job in ids:
        page.get_by_label("Chọn job " + job).check()
    expect(button("Tải CSV tất cả chỉ số")).to_be_visible()
    page.get_by_label("Model làm mốc").select_option(ids[1])
    expect(button("Tải CSV tất cả chỉ số")).to_be_visible()
    print("PASS comparison and CSV")
    expected_gt = {
        p.name: sum(o["classTitle"] == "person" and o["geometryType"] == "rectangle"
                    for o in json.loads((Path("gt") / (p.name + ".json")).read_bytes())["objects"])
        for p in images
    }
    devices = set()
    for job in ids:
        with page.expect_response("**/jobs/" + job + "/result") as response:
            page.goto(base + "/workspace?job=" + job)
        result = response.value.json()
        summary = result["summary"]
        assert summary["evaluated_images"] == len(images) and summary["target_classes"] == ["person"]
        assert not summary["failed_images"] and not summary["missing_gt_images"]
        assert {row["file"]: row["num_gt"] for row in result["per_image"]} == expected_gt
        devices.add(summary["actual_device"])
        print(job, summary["actual_device"], summary["mAP"], summary["total_time_sec"], summary["detection_counts"])
        (out / f"{job}.json").write_text(response.value.text(), encoding="utf8")
        sample = next(row for row in result["per_image"] if row["num_pred"])
        page.get_by_role("button").filter(has_text=sample["file"]).click()
        button("Reject").first.click()
        assert len(download("Tải YOLO .txt", job + "-reject.txt").splitlines()) == sample["num_pred"] - 1
        button("Accept").first.click()
        assert len(download("Tải YOLO .txt", job + ".txt").splitlines()) == sample["num_pred"]
        expect(button("Chỉnh nhãn")).to_be_visible()
        button("Chỉnh nhãn").click()
        expect(page.locator("canvas").first).to_be_visible()
        expect(button("Tải YOLO .txt")).to_be_enabled()
        page.screenshot(path=out / f"{job}.png")
    assert devices == {"cuda", "remote", "docker"}, devices
    print("PASS review for all sources")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int)
    parser.add_argument("image_id")
    parser.add_argument("output", type=Path, help="Reuse only to resume the same run")
    args = parser.parse_args()
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", args.image_id):
        parser.error("Expected the trusted local image ID")
    args.output.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        try:
            exercise(page, f"http://127.0.0.1:{args.port}", args.image_id, args.output)
            assert not errors, errors
        except Exception:
            page.screenshot(path=args.output / "failure.png")
            raise
        finally:
            browser.close()
