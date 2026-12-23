"""Single-process trusted image manager. Run only locally pinned image IDs."""
import asyncio
import hashlib
import json
import os
import re
import secrets
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .runtime import Runtime, DockerRuntime, docker, resource_flags
from .validation import LIMIT, inspect_tar

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", encoding="utf-8-sig")
FIXTURE = ROOT / "examples/custom_model_api/server.py"
FIXTURE_SHA = hashlib.sha256(FIXTURE.read_bytes()).hexdigest()


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=64, pattern=r"^[\w .-]+$")
    version: str = Field(pattern=r"^[\w.-]{1,32}$")


class RegistrySubmission(Submission):
    reference: str = Field(max_length=255, pattern=(
        r"^((docker\.io|ghcr\.io)/[a-z0-9]+([._-][a-z0-9]+)*"
        r"(/[a-z0-9]+([._-][a-z0-9]+)*)+(:[\w][\w.-]{0,127}|@sha256:[a-f0-9]{64})"
        r"|127\.0\.0\.1:15000/m25/(person|invalid|yolo26n):v1)$"
    ))


class Lease(BaseModel):
    model_config = ConfigDict(extra="forbid")
    image_id: str = Field(pattern=r"^[a-f0-9]{16}$")
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class Manager:
    def __init__(self, root, ttl=60):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.ttl = ttl
        self.capacity = int(os.getenv("M25_RUNTIME_SLOTS", "1"))
        if self.capacity not in (1, 2):
            raise ValueError("Expected one or two runtime slots")
        self.image = os.getenv("M25_FIXTURE_IMAGE", "").strip()
        if self.image:
            resource_flags()
            if not re.fullmatch(r"sha256:[0-9a-f]{64}", self.image):
                raise RuntimeError("M25_FIXTURE_IMAGE must be a full local image ID")
            if docker("image", "inspect", "--format", "{{.Id}}", self.image) != self.image:
                raise RuntimeError("Unexpected fixture image ID")
        self.digest = self.image[7:] if self.image else FIXTURE_SHA
        self.pull_lock = threading.Lock()
        self.trusted = {self.digest}
        if self.image:
            self.trusted.update(i[7:] for i in os.getenv("M25_TRUSTED_IMAGE_IDS", "").split()
                                if re.fullmatch("sha256:[0-9a-f]{64}", i))
        self.images = {}
        self.leases = {}
        self.live = {}
        for path in root.glob("*.json"):
            row = json.loads(path.read_text(encoding="utf8"))
            if "job_id" in row:
                self.leases[row["job_id"]] = row
                if row["state"] != "released":
                    if row.get("docker"):
                        DockerRuntime.remove(row["id"])
                    self.save(row, "expired")
                    self.save(row, "released")
            else:
                self.images[row["id"]] = row
                if row.get("docker") and row["state"] == "testing":
                    DockerRuntime.remove(row["id"])
                if row["fixture"] and (row["digest"] not in self.trusted or row.get("docker") != bool(self.image)) and row["state"] in ("ready", "pending_review"):
                    self.save(row, "revoked", report="Mẫu đã thay đổi, cần kiểm tra lại.")
                if row["state"] in ("received", "scanning", "pulling", "inspecting", "verifying", "testing", "approved") or row.get("report") == "Chờ kiểm tra":
                    self.save(row, "failed", report="Interrupted validation")
        for path in root.glob("upload-*.part"):
            path.unlink()

    def save(self, row, state, **fields):
        with self.lock:
            updated = dict(row, state=state, **fields)
            updated["history"] = [*row.get("history", []), state]
            path = self.root / (row["id"] + ".json")
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(updated), encoding="utf8")
            tmp.replace(path)
            row.update(updated)
            return row.copy()

    def submit(self, spec, path=None, sha=None, *, uid=None, demo=False):
        with self.lock:
            registry = isinstance(spec, RegistrySubmission)
            if uid is not None:
                old = self.require_idle(uid)
                if not old["fixture"] or registry != bool(old.get("reference")):
                    raise HTTPException(409, "Không thể sửa TAR hoặc đổi loại nguồn.")
                if old["state"] == "ready" and not demo:
                    raise HTTPException(409, "Người duyệt cần thu hồi image trước khi sửa.")
            if registry and not self.image:
                raise HTTPException(409, "Registry cần Image Manager ở chế độ Docker.")
            fixture = path is None
            if any((r["name"], r["version"]) == (spec.name, spec.version) or
                   (sha and r["archive_sha256"] == sha) for r in self.images.values() if r["id"] != uid):
                raise HTTPException(409, "Tên và phiên bản hoặc nội dung đã tồn tại")
            if path and sum(p.stat().st_size for p in self.root.glob("*.tar")) + path.stat().st_size > 8*LIMIT:
                raise HTTPException(413, "Kho cách ly mô phỏng đã đạt giới hạn 128 MiB")
            history = self.images[uid]["history"] if uid else []
            uid = uid or secrets.token_hex(8)
            row = dict(spec.model_dump(), id=uid, fixture=fixture, archive_sha256=sha,
                       digest=self.digest if fixture and not registry else None, docker=bool(self.image) and fixture,
                       classes={}, history=history, created=time.time(), report="Chờ kiểm tra")
            if path:
                path.replace(self.root / (uid + ".tar"))
            self.save(row, "received" if registry else "quarantined")
            self.images[uid] = row
            return row.copy()

    def runtime(self, uid, row):
        if not self.image:
            return Runtime()
        yolo = row.get("reference") == "127.0.0.1:15000/m25/yolo26n:v1"
        return DockerRuntime(row["digest"], uid, yolo=yolo)

    def pull(self, row):
        ref = row["reference"]
        with self.pull_lock:
            self.save(row, "pulling", report="Đang tải image từ Registry.")
            docker("pull", "--quiet", ref, timeout=900)
            self.save(row, "inspecting", report="Đang đọc hệ điều hành, kiến trúc và Image ID.")
            platform, image = docker("image", "inspect", "--format", "{{.Os}}/{{.Architecture}} {{.Id}}", ref).split()
            if platform not in ("linux/amd64", "linux/arm64") or not re.fullmatch("sha256:[0-9a-f]{64}", image):
                self.save(row, "rejected", report="Cần Linux AMD64 hoặc ARM64 và Image ID SHA-256 hợp lệ.")
                return False
            self.save(row, "verifying", platform=platform, digest=image[7:], report="Đang đối chiếu Image ID.")
            if row["digest"] not in self.trusted:
                self.save(row, "rejected", report="Image ID chưa nằm trong danh sách tin cậy. Chưa chạy container.")
                return False
            return True

    def require_idle(self, uid):
        row = self.get(uid)
        if (row["state"] not in ("ready", "pending_review", "rejected", "failed", "revoked", "quarantined")
                or row["report"] == "Chờ kiểm tra"
                or any(self.leases[j]["image_id"] == uid for j in self.live)):
            raise HTTPException(409, "Image đang kiểm tra hoặc chạy job.")
        return row

    def delete(self, uid):
        with self.lock:
            row = self.require_idle(uid)
            (self.root / (uid + ".json")).unlink()
            del self.images[uid]
            if not row["fixture"]:
                (self.root / (uid + ".tar")).unlink(missing_ok=True)
            return {"ok": True}

    def validate(self, uid):
        with self.lock:
            row = self.images[uid]
            if row["state"] not in ("quarantined", "received"):
                return
            if not row.get("reference"):
                self.save(row, "scanning")
        try:
            if not row["fixture"]:
                arch, count = inspect_tar(self.root / (uid + ".tar"))
                self.save(row, "quarantined", report=f"Linux {arch.upper()} · {count} layer. Chỉ kiểm tra cấu trúc, chưa quét bảo mật. Cấm thực thi.")
                return
            if row.get("reference") and not self.pull(row):
                return
            self.save(row, "testing", report="Đang thử /health, /classes và /predict với hai ảnh.")
            runtime = self.runtime(uid, row)
            try:
                classes = runtime.start(test=True)
            finally:
                runtime.close()
            with self.lock:
                if row["state"] == "testing":
                    self.save(row, "pending_review", classes=classes, report="Đã kiểm tra API, lớp, ảnh có và không có box. Đã dừng mẫu thử.")
        except Exception:
            if row["state"] in ("pulling", "inspecting"):
                self.save(row, "failed", report="Không tải được image. Kiểm tra tên, phiên bản, quyền đọc và mạng." if row["state"] == "pulling" else "Không đọc được metadata của image.")
                return
            self.save(row, "failed" if row["fixture"] else "rejected",
                      report="Kiểm thử mẫu thất bại" if row["fixture"] else "TAR không hợp lệ hoặc ngoài định dạng hỗ trợ")

    def get(self, uid):
        if uid not in self.images:
            raise HTTPException(404, "Image không tồn tại")
        return self.images[uid]

    def review(self, uid, action, digest):
        with self.lock:
            row = self.get(uid)
            if action == "approve" and row["fixture"] and row["state"] == "pending_review":
                if digest != row["digest"] or digest not in self.trusted:
                    raise HTTPException(409, "Phiên bản mẫu đã thay đổi")
                self.save(row, "approved")
                return self.save(row, "ready")
            if action == "reject" and row["state"] in ("pending_review", "quarantined") and row["report"] != "Chờ kiểm tra":
                return self.save(row, "rejected")
            if action == "revoke" and row["state"] == "ready":
                result = self.save(row, "revoked")
                for job in list(self.live):
                    if self.leases[job]["image_id"] == uid:
                        self.release(job, "cancelled")
                return result
            raise HTTPException(409, "Trạng thái không cho phép thao tác này")

    def allocate(self, job, spec):
        with self.lock:
            row = self.get(spec.image_id)
            if (not row["fixture"] or row["state"] != "ready" or row["digest"] != spec.digest
                    or spec.digest not in self.trusted):
                raise HTTPException(409, "Image chưa sẵn sàng hoặc digest sai")
            if job in self.leases:
                old = self.leases[job]
                if old["image_id"] == row["id"] and old["state"] in ("ready", "running"):
                    return self.heartbeat(job)
                raise HTTPException(409, "Job đã kết thúc hoặc khác image")
            if len(self.live) >= self.capacity:
                raise HTTPException(429, "Đã hết quota runtime local")
            lease = dict(id=secrets.token_hex(12), job_id=job, docker=bool(self.image), **spec.model_dump())
            self.leases[job] = lease
            self.save(lease, "requested")
            try:
                self.save(lease, "provisioning")
                runtime = self.live[job] = self.runtime(lease["id"], row)
                self.save(lease, "starting")
                if runtime.start() != row["classes"]:
                    raise ValueError("Classes changed")
                return self.save(lease, "ready", expires=time.time()+self.ttl)
            except Exception as exc:
                self.release(job, "failed")
                raise HTTPException(503, "Runtime không khởi động được") from exc

    def heartbeat(self, job, connect=False):
        with self.lock:
            lease = self.leases.get(job)
            if job not in self.live or lease["state"] not in ("ready", "running"):
                raise HTTPException(409, "Runtime đã thu hồi")
            if lease["expires"] <= time.time():
                self.release(job, "expired")
                raise HTTPException(409, "Runtime hết hạn")
            if lease["state"] != "running":
                self.save(lease, "running")
            lease["expires"] = time.time()+self.ttl
            if connect:
                runtime = self.live[job]
                return {"docker": bool(self.image), "port": runtime.port, "token": runtime.token, "digest": lease["digest"], "image_id": lease["image_id"]}
            return lease.copy()

    def release(self, job, reason="completed"):
        with self.lock:
            if job not in self.live:
                return self.leases.get(job, {"state": "released"})
            lease = self.leases[job]
            if lease["state"] != "cleanup_failed":
                self.save(lease, reason)
            self.save(lease, "releasing")
            try:
                self.live[job].close()
            except Exception as exc:
                self.save(lease, "cleanup_failed")
                raise HTTPException(503, "Thu hồi runtime thất bại") from exc
            del self.live[job]
            return self.save(lease, "released")

    def reap(self, shutdown=False):
        with self.lock:
            for job in list(self.live):
                row = self.leases[job]
                if shutdown or row["state"] == "cleanup_failed" or row["expires"] <= time.time():
                    try:
                        self.release(job, "expired")
                    except HTTPException:
                        pass


@asynccontextmanager
async def lifespan(app):
    workspace = Path(os.getenv("WORKSPACE", "workspace")).resolve()
    root = Path(os.getenv("M25_IMAGE_STORE", str(workspace) + "-image-store")).resolve()
    if root.is_relative_to(workspace) or workspace.is_relative_to(root):
        raise RuntimeError("Use an image store separate from WORKSPACE")
    app.state.manager = Manager(root / "simulation-v1")
    async def sweep():
        while True:
            await asyncio.sleep(2)
            await asyncio.to_thread(app.state.manager.reap)
    task = asyncio.create_task(sweep())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.to_thread(app.state.manager.reap, True)


app = FastAPI(lifespan=lifespan, openapi_url=None)


@app.middleware("http")
async def private(request: Request, call_next):
    if request.method == "GET" and request.url.path == "/health":
        return JSONResponse({"status": "ok", "mode": "docker" if app.state.manager.image else "simulation"})
    key = os.getenv("M25_MANAGER_KEY", "")
    if (os.getenv("M25_IMAGE_SIMULATION") != "1" or len(key) < 32 or request.headers.get("origin") or
            not secrets.compare_digest(request.headers.get("x-manager-key", "").encode(), key.encode())):
        return JSONResponse({"detail": "Unauthorized"}, status_code=401)
    return await call_next(request)


@app.get("/images")
def images():
    m = app.state.manager
    with m.lock:
        return [dict(r) for r in sorted(m.images.values(), key=lambda r: -r["created"])]


@app.get("/images/{uid}")
def image(uid: str):
    return app.state.manager.get(uid).copy()


@app.post("/fixtures", status_code=202)
def fixture(body: Submission, tasks: BackgroundTasks):
    m = app.state.manager
    row = m.submit(body)
    tasks.add_task(m.validate, row["id"])
    return row


@app.post("/registry", status_code=202)
def registry(body: RegistrySubmission, tasks: BackgroundTasks):
    return fixture(body, tasks)


@app.put("/images/{uid}", status_code=202)
def update(uid: str, body: RegistrySubmission | Submission, tasks: BackgroundTasks, demo: bool = False):
    m = app.state.manager
    row = m.submit(body, uid=uid, demo=demo)
    tasks.add_task(m.validate, uid)
    return row


@app.delete("/images/{uid}")
def delete(uid: str):
    return app.state.manager.delete(uid)


@app.post("/archives", status_code=202)
async def archive(request: Request, tasks: BackgroundTasks, name: str, version: str):
    m = app.state.manager
    try:
        spec = Submission(name=name, version=version)
    except ValueError:
        raise HTTPException(422, "Tên hoặc phiên bản không hợp lệ") from None
    path = m.root / ("upload-" + secrets.token_hex(16) + ".part")
    digest = hashlib.sha256()
    try:
        with path.open("xb") as out:
            async for chunk in request.stream():
                if out.tell() + len(chunk) > LIMIT:
                    raise HTTPException(413, "Giới hạn 16 MiB")
                digest.update(chunk)
                out.write(chunk)
            if not out.tell():
                raise HTTPException(422, "File trống")
        row = m.submit(spec, path, digest.hexdigest())
        tasks.add_task(m.validate, row["id"])
        return row
    finally:
        path.unlink(missing_ok=True)


@app.post("/images/{uid}/{action}")
def review(uid: str, action: str, digest: str = ""):
    return app.state.manager.review(uid, action, digest)


@app.get("/runtimes/{job}")
def runtime_status(job: str):
    m = app.state.manager
    with m.lock:
        if job not in m.leases:
            raise HTTPException(404)
        return m.leases[job].copy()


@app.post("/runtimes/{job}")
def allocate(job: str, body: Lease):
    return app.state.manager.allocate(job, body)


@app.post("/runtimes/{job}/heartbeat")
def heartbeat(job: str):
    return app.state.manager.heartbeat(job)


@app.post("/runtimes/{job}/connect")
def connect(job: str):
    return app.state.manager.heartbeat(job, connect=True)


@app.delete("/runtimes/{job}")
def release(job: str, reason: str = Query(pattern="^(failed|completed|cancelled)$")):
    return app.state.manager.release(job, reason)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("M25_MANAGER_PORT", "9010")), access_log=False)
