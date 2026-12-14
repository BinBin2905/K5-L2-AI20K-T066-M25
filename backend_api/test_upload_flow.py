import io
import json
import zipfile

import pytest
from fastapi import UploadFile
from PIL import Image

from backend_api.core import ApiError, Settings
from backend_api.services.upload_service import UploadService
from backend_api.services import upload_service


def file(name: str, data: bytes) -> UploadFile:
    return UploadFile(filename=name, file=io.BytesIO(data))


def jpeg() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (16, 16), "red").save(output, format="JPEG")
    return output.getvalue()


def archive(files: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as zipped:
        for name, data in files.items():
            zipped.writestr(name, data)
    return output.getvalue()


def test_path_and_upload_share_hash_and_gt_links(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    monkeypatch.setenv("ALLOWED_IMPORT_ROOTS", str(tmp_path))
    uploads = UploadService(Settings())
    src = tmp_path / "source"
    src.mkdir()
    (src / "a.jpg").write_bytes(jpeg())
    (src / "a.txt").write_text("0 0.5 0.5 0.2 0.2\n")
    for root in (tmp_path.parent, tmp_path):
        with pytest.raises(ApiError):
            uploads.import_from_path("images", str(root), None, None, None, None)
    images = uploads.import_from_path("images", str(src), None, None, None, None)
    direct = uploads.save("images", [file("a.jpg", jpeg())], None, None, None, None)
    assert images["content_hash"] == direct["content_hash"]
    assert images["sample_files"] == ["a.jpg"] and images["skipped"] == 1
    gt = uploads.import_from_path("gt", str(src / "a.txt"), None, images["upload_id"], None, None)
    assert gt["converted"] and uploads.get(images["upload_id"])["linked_upload_id"] == gt["upload_id"]


def test_gt_defaults_to_yolo_and_requires_matching_images(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    uploads = UploadService(Settings())
    images = uploads.save("images", [file("a.jpg", jpeg())], None, None, None, None)
    with pytest.raises(ApiError):
        uploads.save("gt", [file("a.txt", b"0 0.5 0.5 0.2 0.2\n")], None, None, None, None)
    with pytest.raises(ApiError):
        uploads.save("gt", [file("datasetninja/a.json", b"{}")], None, images["upload_id"], "yolo", None)
    with pytest.raises(ApiError):
        uploads.save("gt", [file("a.txt", b"not a YOLO label\n")], None, images["upload_id"], "yolo", None)
    gt = uploads.save("gt", [file("a.txt", b"0 0.5 0.5 0.2 0.2\n")], None, images["upload_id"], None, None)
    assert gt["ann_format"] == "yolo"
    assert gt["converted"]
    assert gt["linked_upload_id"] == images["upload_id"]
    assert (tmp_path / "uploads" / gt["upload_id"] / "gt_yolo" / "a.txt").is_file()


def test_coco_zip_keeps_only_converted_yolo(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    uploads = UploadService(Settings())
    images = uploads.save("images", [file("a.jpg", jpeg())], None, None, None, None)
    coco = {"images": [{"id": 1, "file_name": "a.jpg", "width": 16, "height": 16}],
            "annotations": [{"id": 1, "image_id": 1, "category_id": 1, "bbox": [2, 2, 4, 4]}],
            "categories": [{"id": 1, "name": "object"}]}
    gt = uploads.save("gt", [file("gt.zip", archive({"labels.json": json.dumps(coco).encode()}))], None, images["upload_id"], "coco", None)
    root = tmp_path / "uploads" / gt["upload_id"]
    assert gt["ann_format"] == "coco" and gt["converted"]
    assert {path.name for path in root.iterdir()} == {"gt_yolo"}
    assert (root / "gt_yolo" / "a.txt").is_file()
    assert (root / "gt_yolo" / "classes.txt").is_file()


@pytest.mark.parametrize("name", ["../outside.jpg", "/outside.jpg", r"C:\outside.jpg"])
def test_gt_image_names_stay_relative(name):
    from convert import _image_relative_path
    with pytest.raises(ValueError):
        _image_relative_path(name)


def test_voc_boxes_use_linked_image_size(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    uploads = UploadService(Settings())
    xml = (b"<annotation><filename>a.jpg</filename><object><name>car</name><bndbox>"
           b"<xmin>2</xmin><ymin>4</ymin><xmax>10</xmax><ymax>8</ymax></bndbox></object></annotation>")
    pair = uploads.save_pair([file("a.jpg", jpeg())], [file("a.xml", xml)], None, "voc", None)
    gt = tmp_path / "uploads" / pair["gt"]["upload_id"] / "gt_yolo"
    assert (gt / "classes.txt").read_text() == "car"
    assert list(map(float, (gt / "a.txt").read_text().split())) == [0, .375, .375, .5, .25]


def test_zip_pair_auto_converts_datasetninja_to_yolo(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    uploads = UploadService(Settings())
    images = uploads.save("images", [file("images.zip", archive({"a.jpg": jpeg()}))], None, None, None, None)
    label = {"size": {"width": 16, "height": 16}, "objects": [
        {"geometryType": "rectangle", "classTitle": "object", "points": {"exterior": [[2, 2], [6, 6]]}}
    ]}
    gt = uploads.save("gt", [file("gt.zip", archive({"a.jpg.json": json.dumps(label).encode()}))], None, images["upload_id"], None, None)
    root = tmp_path / "uploads" / gt["upload_id"]
    assert gt["ann_format"] == "yolo" and gt["converted"]
    assert {path.name for path in root.iterdir()} == {"gt_yolo"}
    assert (root / "gt_yolo" / "a.txt").is_file()


def test_zip_yolo_with_wrapper_follows_image_names(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    uploads = UploadService(Settings())
    images = uploads.save("images", [file("images.zip", archive({"images/a.jpg": jpeg()}))], None, None, None, None)
    gt = uploads.save("gt", [file("gt.zip", archive({"labels/a.txt": b"0 0.5 0.5 0.2 0.2\n"}))], None, images["upload_id"], None, None)
    assert (tmp_path / "uploads" / gt["upload_id"] / "gt_yolo" / "images" / "a.txt").is_file()


def test_pair_is_visible_only_after_gt_conversion(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    uploads = UploadService(Settings())
    convert = upload_service.sandbox.convert

    def check_unpublished(*args, **kwargs):
        assert uploads.list_uploads(None, None) == []
        return convert(*args, **kwargs)

    monkeypatch.setattr(upload_service.sandbox, "convert", check_unpublished)
    images = archive({"images/a.jpg": jpeg()})
    gt = archive({"labels/a.txt": b"0 0.5 0.5 0.2 0.2\n"})
    with pytest.raises(ApiError):
        uploads.save_pair([file("images.zip", images)], [file("gt.txt", b"invalid")], None, None, None)
    assert uploads.list_uploads(None, None) == []
    pair = uploads.save_pair([file("images.zip", images)], [file("gt.zip", gt)], None, None, None)
    assert pair["images"]["linked_upload_id"] == pair["gt"]["upload_id"]
    assert pair["gt"]["linked_upload_id"] == pair["images"]["upload_id"]
    assert len(uploads.list_uploads(None, None)) == 2
