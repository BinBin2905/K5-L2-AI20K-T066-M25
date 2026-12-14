import hashlib
import io
import json
import zipfile

import numpy as np
import pytest
from fastapi import UploadFile

import worker_api
from backend_api.core import ApiError, Settings
from backend_api.services.model_service import ModelService
from runners import RunnerError, detect, load_runner


def zipped(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data if isinstance(data, str) else json.dumps(data))
    return load_runner("predictions", path, "cpu")


@pytest.mark.parametrize("files", [
    {"classes.txt": "car", "x/a.txt": "0 .5 .5 .8 .6 .9", "x/b.txt": ""},
    {"predictions.json": {"classes": ["car"], "predictions": {"x/a.jpg": [[10,20,90,80,.9,0]], "x/b.png": []}}},
    {"instances.json": {"images": [{"id": 1, "file_name": "x/a.jpg"}, {"id": 2, "file_name": "x/b.png"}],
                        "categories": [{"id": 0, "name": "car"}]},
     "results.json": [{"image_id": 1, "bbox": [10,20,80,60], "score": .9, "category_id": 0}]},
])
def test_import_formats(tmp_path, files):
    runner = zipped(tmp_path/"m.zip", files)
    runner.validate_images(["x/a.jpg", "x/b.png"])
    img = np.zeros((100,100,3), np.uint8)
    out, _ = detect(runner, img, .2, .7, "x/a.jpg")
    assert out["boxes"].tolist() == [[10,20,90,80]]
    assert detect(runner, img, .95, .7, "x/a.jpg")[0]["boxes"].numel() == 0
    assert detect(runner, img, .2, .7, "x/b.png")[0]["boxes"].numel() == 0
    with pytest.raises(ValueError):
        runner.validate_images(["x/a.jpg"])


@pytest.mark.parametrize("line", ["0 .5 .5 .1 .1", "1 .5 .5 .1 .1 .7", "0 .5 .5 .1 .1 nan",
                                  "0 .9 .5 .6 .1 .8", "0 .5 .5 .1 .1 1.1"])
def test_bad_detection(tmp_path, line):
    runner = zipped(tmp_path/"m.zip", {"classes.txt": "car", "a.txt": line})
    with pytest.raises(RunnerError):
        detect(runner, np.zeros((100,100,3), np.uint8), .1, .5, "a.jpg")


def test_no_path_traversal(tmp_path):
    with pytest.raises(ValueError):
        zipped(tmp_path/"m.zip", {"classes.txt": "car", "../x.txt": ""})


def test_web_api_edits_require_valid_probe_permission_and_idle_model(tmp_path, monkeypatch):
    from backend_api.services.model_service import sandbox
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    monkeypatch.setenv("M25_DEMO_MODE", "0")
    a, b = "https://model.example.org/a", "https://model.example.org/b"
    monkeypatch.setenv("M25_APPROVED_APIS", f"first={a} next={b}")
    models = ModelService(Settings())
    monkeypatch.setattr(sandbox, "names", lambda *_: {0: "person"})
    name = models.connect_api(a, "Bản A")["name"]
    row, = models.list_models()["models"]
    assert row["display_name"] == "Bản A" and row["api_url"] == a
    edit = dict(name=name, expected_sha256=row["sha256"])
    models.jobs_using = lambda _: ["busy"]
    for action in (lambda: models.connect_api(b, **edit), lambda: models.delete(name)):
        with pytest.raises(ApiError) as exc:
            action()
        assert exc.value.status == 409
    models.jobs_using = lambda _: []
    with pytest.raises(ApiError) as exc:
        models.connect_api("https://unapproved.invalid", **edit)
    assert exc.value.status == 403
    with monkeypatch.context() as ctx:
        def offline(*_):
            raise ApiError(503, "offline", "offline")
        ctx.setattr(sandbox, "names", offline)
        with pytest.raises(ApiError):
            models.connect_api(b, **edit)
    assert models.list_models()["models"] == [row] and not list(models.models_dir.glob(".probe-*"))
    assert models.connect_api(b, "Bản B", **edit)["name"] == name
    updated, = models.list_models()["models"]
    assert updated["api_url"] == b and updated["sha256"] != row["sha256"]
    with pytest.raises(ApiError) as exc:
        models.connect_api(a, **edit)
    assert exc.value.status == 409
    with pytest.raises(ApiError):
        models.connect_api(b)
    again = models.connect_api(a)["name"]
    assert again != name and models.delete(again)["ok"]
    manual = models.models_dir / "admin.api"
    monkeypatch.setenv("M25_APPROVED_APIS", f"first={a} next={b} admin=https://private.example.org")
    manual.write_text("https://private.example.org")
    assert models.list_models()["models"][0]["api_url"] is None
    for protected in (manual.name, "managed-0123456789abcdef.api", "../other.api", "file.pt"):
        with pytest.raises(ApiError):
            models.connect_api(a, name=protected, expected_sha256=row["sha256"])
    with pytest.raises(ApiError):
        models.delete(manual.name)
    assert models.delete(name)["ok"] and manual.is_file()


def test_admin_only_and_checkpoint_policy(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    models = ModelService(Settings())
    for name in ("remote.api", "custom.tar", "model.py", ".probe-hidden.pt"):
        with pytest.raises(ApiError):
            models.save(UploadFile(filename=name, file=io.BytesIO(b"example")))
    with pytest.raises(ApiError):
        models.delete("remote.api")
    path = models.models_dir/"trusted.pt"
    path.write_bytes(b"fixture")
    monkeypatch.setenv("M25_TRUSTED_SHA256", hashlib.sha256(b"fixture").hexdigest())
    assert worker_api.checkpoint(path.name, "custom", True) == str(path)
    path.write_bytes(b"modified")
    with pytest.raises(ValueError, match="Unapproved"):
        worker_api.checkpoint(path.name, "custom", True)
    with pytest.raises(ValueError):
        worker_api.checkpoint("yolo26m.pt", "ultralytics", False)


@pytest.mark.parametrize("url", ["http://example.org", "file:///foo", "https://user:pw@example.org", "https://example.org/?foo"])
def test_external_rejects_unsafe_url(tmp_path, url):
    config = tmp_path/"m.api"
    config.write_text(url)
    with pytest.raises(ValueError):
        load_runner("external", config, "cpu")


def test_external_never_follows_redirects_or_accepts_large_responses(tmp_path, monkeypatch):
    import httpx
    from prediction_sources import ExternalAPIRunner

    path = tmp_path/"approved.api"
    path.write_text("https://example.invalid/v1")
    calls = []

    def reply(request):
        calls.append(request.url.path)
        if request.url.path.endswith("/health"):
            return httpx.Response(200, stream=httpx.ByteStream(b'{"status":"ok"}'))
        return httpx.Response(302, headers={"Location": "http://127.0.0.1/private"})

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        def stream(method, url, **kwargs):
            assert kwargs.pop("trust_env") is False
            assert kwargs["follow_redirects"] is False
            return client.stream(method, url, **kwargs)

        monkeypatch.setattr(httpx, "stream", stream)
        with pytest.raises(ValueError, match="302"):
            ExternalAPIRunner(path, "cpu")
        assert calls == ["/v1/health", "/v1/classes"]
        from contextlib import nullcontext
        response = httpx.Response(200, stream=httpx.ByteStream(b" " * (2 * 1024**2 + 1)))
        monkeypatch.setattr(httpx, "stream", lambda *a, **kw: nullcontext(response))
        with pytest.raises(ValueError, match="2 MiB"):
            ExternalAPIRunner(path, "cpu")
