import io
import json
import tarfile
from threading import Event

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend_api.core import ApiError
from backend_api.services import image_manager_client as api
from image_manager import main
from image_manager.main import Manager, Submission, Lease
from image_manager.validation import LIMIT, inspect_tar
from prediction_sources import ExternalAPIRunner


class Stub:
    port = 10000
    token = "private"

    def start(self, test=False):
        return {"0": "person"}

    def close(self):
        pass


@pytest.fixture(autouse=True)
def clear_image(monkeypatch):
    monkeypatch.delenv("M25_FIXTURE_IMAGE", raising=False)
    monkeypatch.delenv("M25_RUNTIME_GPU", raising=False)
    monkeypatch.delenv("M25_RUNTIME_SLOTS", raising=False)


@pytest.fixture
def manager(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "Runtime", Stub)
    return Manager(tmp_path)


def approve(manager):
    row = manager.submit(Submission(name="Example", version="1"))
    manager.validate(row["id"])
    manager.review(row["id"], "approve", row["digest"])
    return Lease(image_id=row["id"], digest=row["digest"])


def tar(path, extra=None, arch='amd64', layer='layer.tar'):
    entries = {"manifest.json": json.dumps([{"Config":"config.json","Layers":[layer]}]),
               "config.json": json.dumps({"os":"linux","architecture":arch}), "layer.tar":"placeholder"}
    if extra:
        entries[extra] = "not executed"
    with tarfile.open(path, "w") as f:
        for name, content in entries.items():
            item = tarfile.TarInfo(name)
            item.size = len(content)
            f.addfile(item, io.BytesIO(content.encode()))


@pytest.mark.parametrize("layer", ["config.json", "manifest.json", None])
def test_reject_invalid_layer_reference(tmp_path, layer):
    path = tmp_path / "invalid.tar"
    tar(path, layer=layer)
    with pytest.raises(ValueError):
        inspect_tar(path)


def test_runtime_flags(monkeypatch):
    from image_manager.runtime import resource_flags
    monkeypatch.setenv("M25_RUNTIME_CPUS", "0.5")
    monkeypatch.setenv("M25_RUNTIME_MEMORY_MB", "384")
    assert resource_flags() == ["--cpus=0.5", "--memory=384m", "--memory-swap=384m"]
    monkeypatch.setenv("M25_RUNTIME_GPU", "0")
    assert resource_flags()[-2:] == ["--gpus", "device=0"]
    monkeypatch.setenv("M25_RUNTIME_GPU", "all")
    with pytest.raises(ValueError):
        resource_flags()


def test_two_slots(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "Runtime", Stub)
    monkeypatch.setenv("M25_RUNTIME_SLOTS", "2")
    manager = Manager(tmp_path)
    spec = approve(manager)
    manager.allocate("a", spec)
    manager.allocate("b", spec)
    with pytest.raises(HTTPException) as exc:
        manager.allocate("c", spec)
    assert exc.value.status_code == 429
    manager.release("a")
    manager.allocate("c", spec)
    manager.review(spec.image_id, "revoke", "")
    assert not manager.live
    monkeypatch.setenv("M25_RUNTIME_SLOTS", "0")
    with pytest.raises(ValueError):
        Manager(tmp_path)


def test_unsupported_arch(tmp_path):
    p = tmp_path / "bad.tar"
    tar(p, arch="s390x")
    with pytest.raises(ValueError):
        inspect_tar(p)


@pytest.mark.parametrize("cpu,mb", [("nan", "256"), ("3", "256"), ("1", "127"), ("1", "3073")])
def test_runtime_limits(monkeypatch, cpu, mb):
    from image_manager.runtime import resource_flags
    monkeypatch.setenv("M25_RUNTIME_CPUS", cpu)
    monkeypatch.setenv("M25_RUNTIME_MEMORY_MB", mb)
    with pytest.raises(ValueError):
        resource_flags()


@pytest.mark.parametrize("arch", ["amd64", "arm64"])
def test_untrusted_tar_never_runs(manager, tmp_path, monkeypatch, arch):
    def forbidden():
        pytest.fail("No runtime permitted")
    monkeypatch.setattr(main, "Runtime", forbidden)
    p = tmp_path/"sample.tar"
    tar(p, arch=arch)
    spec = Submission(name="Demo", version="1")
    uid = manager.submit(spec, p, "1"*64)["id"]
    manager.validate(uid)
    assert manager.get(uid)["state"] == "quarantined"
    assert arch.upper() in manager.get(uid)["report"]
    with pytest.raises(HTTPException):
        manager.review(uid, "approve", "")
    with pytest.raises(HTTPException):
        manager.allocate("job", Lease(image_id=uid,digest="1"*64))
    with pytest.raises(HTTPException):
        manager.submit(spec)
    with pytest.raises(HTTPException):
        manager.submit(spec, uid=uid, demo=True)
    manager.review(uid, "reject", "")


@pytest.mark.parametrize("name", ["../a", "/file", "a\\file"])
def test_archive_path_rejected(tmp_path, name):
    p = tmp_path/"archive.tar"
    tar(p, name)
    with pytest.raises(ValueError):
        inspect_tar(p)


def test_quota_heartbeat_and_cleanup(manager):
    spec = approve(manager)
    a = manager.allocate("a", spec)
    assert manager.allocate("a", spec)["id"] == a["id"]
    assert manager.heartbeat("a")["expires"] >= a["expires"]
    with pytest.raises(HTTPException) as exc:
        manager.allocate("b", spec)
    assert exc.value.status_code == 429
    manager.leases["a"]["expires"] = 0
    manager.reap()
    assert manager.release("a")["history"][-3:] == ["expired","releasing","released"]
    assert not manager.live
    with pytest.raises(HTTPException):
        manager.allocate("a", spec)
    manager.allocate("b", spec)
    manager.review(spec.image_id, "revoke", "")
    assert not manager.live
    with pytest.raises(HTTPException):
        manager.allocate("c", spec)


def test_restart_and_no_credentials(manager, tmp_path):
    spec = approve(manager)
    manager.allocate("a", spec)
    assert manager.heartbeat("a", connect=True)["token"] == "private"
    restored = Manager(tmp_path)
    assert restored.leases["a"]["state"] == "released"
    assert restored.get(spec.image_id)["state"] == "ready"
    assert all("private" not in f.read_text() for f in tmp_path.glob("*.json"))


@pytest.mark.parametrize("failure", [TimeoutError, ValueError])
def test_start_failure_releases(manager, monkeypatch, failure):
    spec = approve(manager)
    def fail(self):
        raise failure()
    monkeypatch.setattr(Stub, "start", fail)
    with pytest.raises(HTTPException):
        manager.allocate("job", spec)
    assert manager.leases["job"]["state"] == "released"
    assert not manager.live


def test_cleanup_retry(manager, monkeypatch):
    spec = approve(manager)
    manager.allocate("a", spec)
    with monkeypatch.context() as patch:
        patch.setattr(Stub, "close", lambda _: 1/0)
        with pytest.raises(HTTPException):
            manager.release("a")
        assert manager.leases["a"]["state"] == "cleanup_failed"
    manager.reap()
    assert not manager.live


def test_auth_and_size_limits(tmp_path, monkeypatch):
    monkeypatch.setenv("M25_IMAGE_SIMULATION","0")
    with pytest.raises(ApiError):
        api.authorize("test")
    monkeypatch.setenv("M25_IMAGE_SIMULATION","1")
    monkeypatch.setenv("M25_MANAGER_KEY","m"*32)
    monkeypatch.setenv("M25_SUBMIT_KEY","s"*32)
    monkeypatch.setenv("M25_REVIEW_KEY","r"*32)
    monkeypatch.setenv("M25_IMAGE_STORE",str(tmp_path/"store"))
    monkeypatch.setenv("WORKSPACE",str(tmp_path/"work"))
    assert api.authorize("s"*32) == "submit"
    with pytest.raises(ApiError):
        api.authorize("s"*32, "review")
    with TestClient(main.app) as c:
        assert c.get("/images").status_code == 401
        headers={"X-Manager-Key":"m"*32}
        assert c.get("/images",headers={**headers,"Origin":"http://localhost"}).status_code == 401
        res = c.post("/archives?name=one&version=v1",headers=headers,content=b"x"*(LIMIT+1))
        assert res.status_code == 413
        assert not list(tmp_path.rglob("*.part"))


def test_predict_timeout_and_release(monkeypatch):
    def timeout(*args, **kwargs):
        raise httpx.ReadTimeout("test")
    monkeypatch.setattr(httpx, "stream", timeout)
    runner = object.__new__(ExternalAPIRunner)
    runner.public = False
    runner.url, runner.token = "http://127.0.0.1:1234", "mock"
    calls = []
    monkeypatch.setattr(api, "manager", lambda method, path, **kwargs:calls.append(method))
    job = {"job_id":"abc", "model_meta":{"image_id":"mock","sha256":"mock"}}
    with pytest.raises(ValueError, match="unavailable"):
        with api.runtime(job, Event(), lambda state: None):
            runner.request("/predict", data={})
    assert calls == ["POST", "DELETE"]


def test_reject_mutable_tag(tmp_path, monkeypatch):
    monkeypatch.setenv("M25_FIXTURE_IMAGE", "demo:latest")
    with pytest.raises(RuntimeError, match="full local image ID"):
        Manager(tmp_path)


def test_changed_image_revokes_approval(manager, tmp_path, monkeypatch):
    approved = approve(manager)
    pinned = "sha256:" + "a" * 64
    monkeypatch.setenv("M25_FIXTURE_IMAGE", pinned)
    monkeypatch.setattr(main, "docker", lambda *args: pinned)
    restarted = Manager(tmp_path)
    assert restarted.get(approved.image_id)["state"] == "revoked"
    with pytest.raises(HTTPException):
        restarted.allocate("job", approved)


def test_docker_cleanup_matches_lease(monkeypatch):
    commands = []
    def run(*args):
        commands.append(args)
        return "c" * 64
    monkeypatch.setattr("image_manager.runtime.docker", run)
    uid = "a" * 16
    main.DockerRuntime.remove(uid)
    assert "name=^/m25-fixture-" + uid + "$" in commands[0]
    assert "label=m25.lease=m25-fixture-" + uid in commands[0]
    assert commands[1] == ("rm", "-f", "c" * 64)


def test_registry_pull_trust_review_and_delete(tmp_path, monkeypatch):
    pinned = "sha256:" + "a" * 64
    monkeypatch.setenv("M25_FIXTURE_IMAGE", pinned)
    calls = []
    def docker(*args, **kwargs):
        calls.append(args)
        if args[0] == "pull":
            return args[-1]
        if args[-1] == pinned:
            return pinned
        return "linux/amd64 " + (pinned if args[-1].endswith(":v1") else "sha256:" + "b" * 64)
    monkeypatch.setattr(main, "docker", docker)
    runs = []
    monkeypatch.setattr(main, "DockerRuntime", lambda digest, uid, *, yolo: runs.append(digest) or Stub())
    manager = Manager(tmp_path)
    for ref in ("127.0.0.1:15000/m25/yolo26n:v1", "127.0.0.1:15000/m25/person:v1", "127.0.0.1:15000/m25/invalid:v1"):
        assert main.RegistrySubmission(name="demo", version="1", reference=ref).reference == ref
    for ref in ["127.0.0.1:15000/other/model:v1", "127.0.0.1:5000/m25/person:v1", "ghcr.io/org/model", "https://ghcr.io/org/model:v1", "other.invalid/org/model:v1", "--help"]:
        with pytest.raises(ValueError):
            main.RegistrySubmission(name="model", version="1", reference=ref)
    for version in ("v2", "v1"):
        spec = main.RegistrySubmission(name="model", version=version, reference="ghcr.io/org/model:" + version)
        uid = manager.submit(spec)["id"]
        with pytest.raises(HTTPException):
            manager.delete(uid)
        with pytest.raises(HTTPException):
            manager.submit(spec, uid=uid)
        manager.validate(uid)
        row = manager.get(uid)
        assert ("pull", "--quiet", spec.reference) in calls
        if version == "v2":
            assert row["state"] == "rejected" and not runs
        else:
            assert row["history"] == ["received", "pulling", "inspecting", "verifying", "testing", "pending_review"]
            manager.review(uid, "approve", row["digest"])
            manager.allocate("job", Lease(image_id=uid, digest=row["digest"]))
            assert runs == [pinned[7:]] * 2
            with pytest.raises(HTTPException):
                manager.delete(uid)
            with pytest.raises(HTTPException):
                manager.submit(spec, uid=uid, demo=True)
            manager.release("job")
            with pytest.raises(HTTPException):
                manager.submit(spec, uid=uid)
            fixed = main.RegistrySubmission(name="new", version="2", reference="ghcr.io/org/model:v2")
            changed = manager.submit(fixed, uid=uid, demo=True)
            assert changed["id"] == uid and changed["state"] == "received"
            assert not changed["digest"] and not changed["classes"] and not changed.get("platform")
            with pytest.raises(HTTPException):
                manager.review(uid, "approve", pinned[7:])
            manager.validate(uid)
            assert manager.get(uid)["state"] == "rejected" and len(runs) == 2
            monkeypatch.setenv("M25_IMAGE_SIMULATION", "1")
            monkeypatch.setenv("M25_MANAGER_KEY", "m"*32)
            monkeypatch.setattr(main.app.state, "manager", manager, raising=False)
            client = TestClient(main.app, headers={"X-Manager-Key": "m"*32})
            result = client.put(f"/images/{uid}", json=spec.model_dump())
            assert result.status_code == 202 and result.json()["reference"] == spec.reference
            assert manager.get(uid)["state"] == "pending_review" and len(runs) == 3
            assert Manager(tmp_path).get(uid)["history"].count("received") == 3
        manager.delete(uid)
        assert uid not in manager.images and not (tmp_path / (uid + ".json")).exists()


def test_demo_permissions_and_public_api(tmp_path, monkeypatch):
    from backend_api.services import model_service
    from backend_api.core import Settings
    from prediction_sources import public_stream
    import socket
    monkeypatch.setenv("M25_IMAGE_SIMULATION", "1")
    monkeypatch.setenv("M25_DEMO_MODE", "1")
    monkeypatch.setenv("M25_APPROVED_APIS", "")
    assert api.authorize("", "submit") == api.authorize("", "review") == "demo"
    monkeypatch.setattr(model_service.sandbox, "names", lambda *_: {0: "person"})
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    models = model_service.ModelService(Settings())
    for url in ("http://example.org", "https://example.org?secret=1", "https://user@example.org"):
        with pytest.raises(ApiError):
            models.connect_api(url)
    name = models.connect_api("https://example.org/model")["name"]
    assert (models.models_dir / name).read_text().startswith("public+https://")
    monkeypatch.setenv("M25_DEMO_MODE", "0")
    with pytest.raises(ApiError):
        models.delete(name)
    monkeypatch.setenv("M25_DEMO_MODE", "1")
    models.jobs_using = lambda _: ["busy"]
    with pytest.raises(ApiError) as exc:
        models.delete(name)
    assert exc.value.status == 409
    models.jobs_using = lambda _: []
    assert models.delete(name)["ok"]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_: [(0, 0, 0, "", ("127.0.0.1", 443))])
    with pytest.raises(ValueError, match="public IPv4"):
        with public_stream("GET", "https://example.org/health", headers={}):
            pytest.fail("Private address was accepted")


def test_public_api_pins_https_and_sends_no_worker_token(tmp_path, monkeypatch):
    import socket
    endpoint = "https://model.example.org"
    path = tmp_path / "demo.api"
    path.write_text("public+" + endpoint)
    monkeypatch.setenv("M25_API_TOKENS", json.dumps({endpoint: "private"}))
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_: [(0, 0, 0, "", ("1.1.1.1", 443))])
    def answer(request):
        assert request.url.host == "1.1.1.1"
        assert request.headers["Host"] == request.extensions["sni_hostname"] == "model.example.org"
        assert "authorization" not in request.headers
        body = b'{"status":"ok"}' if request.url.path == "/health" else b'{"classes":{"0":"car"}}'
        return httpx.Response(200, stream=httpx.ByteStream(body))
    client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: client(transport=httpx.MockTransport(answer), **kw))
    assert ExternalAPIRunner(path, "cpu").names == {"0": "car"}


def test_yolo_probe_requires_valid_person():
    from image_manager.runtime import validate_people

    row = {"bbox": [1, 2, 20, 30], "confidence": .7, "class_id": 0}
    validate_people([row], 32, 32)
    for invalid in ([], [dict(row, class_id=3)], [dict(row, confidence=float("nan"))],
                    [dict(row, bbox=[1, 2, 33, 30])]):
        with pytest.raises(ValueError):
            validate_people(invalid, 32, 32)
