"""Private HTTP interface for a single pre-label worker. Run from the repo root."""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import torch
from prediction_sources import ExternalAPIRunner
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StrictInt

from config import PipelineConfig
from convert import convert_to_yolo
from gt_loader import gt_scope, model_candidates, resolve_gt_mapping
from pipeline import PreLabelPipeline
from runners import RUNNERS, RunnerCache, file_version, normalize_names, read_names, runner_suffix

if __name__ == "__main__":
    load_dotenv(Path(__file__).resolve().parents[1] / ".env", encoding="utf-8-sig")

root = Path(os.getenv("WORKSPACE", "workspace")).resolve()
app = FastAPI(title="M25 sandbox", docs_url=None, redoc_url=None)
cache = RunnerCache()
metadata_lock = threading.Lock()
log = logging.getLogger("sandbox")


@app.middleware("http")
async def private_api(request: Request, call_next):
    probe = request.method == "GET" and request.url.path == "/health"
    if not probe and (request.headers.get("origin") or request.headers.get("X-M25-Client") != "backend"):
        return JSONResponse({"detail": "Internal requests only"}, status_code=403)
    return await call_next(request)


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=422)


def child(parent: Path, name: str) -> Path:
    path = (parent / name).resolve()
    if path == parent or not path.is_relative_to(parent):
        raise ValueError("Invalid workspace path")
    return path


def directory(kind, uid):
    if not re.fullmatch("[a-f0-9]{12}", uid):
        raise ValueError("Invalid workspace ID")
    return child(root / kind, uid)


def checkpoint(name, framework, uploaded):
    if not re.fullmatch(r"[\w.\-]+\.(pt|onnx|zip|api)", name) or framework not in RUNNERS or not name.endswith(runner_suffix(framework)):
        raise ValueError("Invalid checkpoint or runner")
    trusted = os.getenv("M25_TRUSTED_SHA256", "").strip() if framework not in ("external", "predictions") else ""
    if not uploaded and trusted:
        raise ValueError("Upload an approved checkpoint first")
    if not uploaded and framework == "ultralytics":
        return name
    path = child(root / "models", name)
    if not path.is_file():
        raise ValueError("Checkpoint missing in sandbox workspace")
    if trusted:
        with path.open("rb") as fh:
            if hashlib.file_digest(fh, "sha256").hexdigest() not in trusted.lower().split():
                raise ValueError("Unapproved checkpoint SHA-256")
    return str(path)


@app.get("/health")
def health():
    available = torch.cuda.is_available()
    return {"cuda_available": available, "gpu_name": torch.cuda.get_device_name(0) if available else None}


@app.get("/runners")
def profiles():
    return [{"id": key, "label": runner.label, "suffix": runner_suffix(key),
             "hint": runner.hint, "benefit": runner.benefit, "limitation": runner.limitation}
            for key, runner in RUNNERS.items()]


def runner_names(framework, path, runner_cache):
    if framework == "external" or not Path(path).is_absolute():
        return read_names(framework, path)
    file = Path(path)
    sidecar = file.parent / ".metadata" / f"{file.name}.{framework}.classes.json"
    with metadata_lock:
        version = file_version(path)
        if sidecar.is_file():
            try:
                data = json.loads(sidecar.read_text(encoding="utf8"))
                if data.get("version") == list(version):
                    return normalize_names(data["names"])
            except (OSError, ValueError, KeyError):
                pass
        names = (runner_cache.prepare_names(framework, path, version)
                 if framework == "ultralytics" else read_names(framework, path))
        if version != file_version(path):
            raise ValueError("Checkpoint changed during inspection")
        sidecar.parent.mkdir(exist_ok=True)
        tmp = sidecar.with_suffix(".tmp")
        tmp.write_text(json.dumps({"version": version, "names": names}), encoding="utf8")
        tmp.replace(sidecar)
        return names


@app.post("/predictions/{name}/validate")
def validate_predictions(name: str):
    if not re.fullmatch(r"[\w.\-]+\.zip", name):
        raise ValueError("Invalid archive name")
    try:
        staged = child(root / "models", f".{name}.uploading")
        return normalize_names(RUNNERS["predictions"](staged, "cpu").names)
    except Exception as exc:
        raise HTTPException(422, f"Invalid predictions ZIP: {exc}") from exc


class Inspect(BaseModel):
    framework: str
    name: str
    uploaded: bool


@app.post("/models/inspect")
def inspect_model(body: Inspect):
    path = checkpoint(body.name, body.framework, body.uploaded)
    try:
        return runner_names(body.framework, path, cache)
    except Exception as exc:
        raise HTTPException(422, f"{body.framework}: {exc}") from exc


class Mapping(BaseModel):
    labels: list[str]
    names: dict[int, str]
    classes: list | None = None
    overrides: dict[str, StrictInt] | None = None
    resolve: bool = False


@app.post("/mapping")
def mapping(body: Mapping):
    if body.resolve:
        return resolve_gt_mapping(body.labels, body.names, body.classes, body.overrides)
    scope = gt_scope(body.labels, body.classes)
    if not scope:
        raise ValueError("GT thiếu danh sách lớp. Kiểm tra classes.txt.")
    candidates = model_candidates(body.names)
    rows = []
    for gid in sorted(scope):
        label = body.labels[gid]
        ids = candidates.get(label.strip().casefold(), [])
        rows.append({"name": label, "id": ids[0] if len(ids) == 1 else None})
    return rows


class Conversion(BaseModel):
    source: str
    format: str
    images_id: str | None
    output_id: str
    geometry: list[str]
    classes_file: str | None


@app.post("/convert")
def convert(body: Conversion):
    directory("uploads", body.output_id)
    uploads = root / "uploads"
    staging = body.source.split("/")[0]
    if staging not in (f".{body.output_id}.in", f".{body.output_id}.tmp"):
        raise ValueError("Invalid staging directory")
    src = child(uploads, staging)
    gt = child(uploads, body.source)
    if not gt.is_relative_to(src) or not gt.exists():
        raise ValueError("GT source missing or outside staging directory")
    images = directory("uploads", body.images_id) if body.images_id else src / ".no-images"
    output = child(uploads, f".{body.output_id}.yolo/gt_yolo")
    classes = child(src, body.classes_file) if body.classes_file else None
    try:
        return convert_to_yolo(gt, body.format, images, output,
                               geometry_filter=tuple(body.geometry), classes_file=classes)
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


def load_job(job_id):
    folder = directory("jobs", job_id)
    path = folder / "job.json"
    if not path.is_file():
        raise HTTPException(404, "Missing job.json. Check shared WORKSPACE.")
    job = json.loads(path.read_text(encoding="utf8"))
    if job["job_id"] != job_id:
        raise ValueError("Job ID mismatch")
    cfg = job["config"]
    images = directory("uploads", cfg["images_upload_id"])
    gt = directory("uploads", cfg["gt_upload_id"]) if cfg.get("gt_upload_id") else None
    if not images.is_dir() or (gt and not gt.is_dir()):
        raise HTTPException(409, "Missing dataset in sandbox workspace")
    if gt and (gt / "gt_yolo").is_dir():
        gt /= "gt_yolo"
    return job, folder, images, gt


@app.post("/jobs/{job_id}/preview")
def preview(job_id: str):
    job, folder, images, gt = load_job(job_id)
    if job["status"] != "done" or not gt:
        raise ValueError("Preview requires a completed job with GT")
    prelabel = child(folder, Path(job["model"]).stem + "_prelabel")
    cmd = [sys.executable, "-X", "utf8", str(Path(__file__).with_name("preview_gt.py")),
           "--gt", str(gt), "--images", str(images), "--output", str(folder / "preview_compare"),
           "--preview-with-prelabel", "--prelabel", str(prelabel), "--class-names", str(folder / "class_names.json")]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=600)
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(500, "Preview timeout 600s") from exc
    if proc.returncode:
        raise HTTPException(500, proc.stderr.decode(errors="replace")[-300:] or "Preview failed")
    return {"ok": True}


class Execution:
    """One owner of the inference cache. The API holds the queue and persists snapshots."""
    def __init__(self, job_id, pipeline, endpoint_sha=None):
        self.id = job_id
        self.pipe = pipeline
        self.endpoint_sha = endpoint_sha
        self.cancel = threading.Event()
        self.last_poll = time.monotonic()
        self.snapshot = {"state": "prepare"}

    def update(self, done, total):
        self.snapshot = {"state": "running", "done": done, "total": total,
                         "counters": dict(self.pipe.counters), "fallback": self.pipe.fallback}
        if time.monotonic() - self.last_poll > 60:
            self.cancel.set()

    def run(self):
        try:
            self.pipe.prepare()
            if self.endpoint_sha and self.pipe.model.endpoint_sha != self.endpoint_sha:
                raise ValueError("Endpoint changed before inference")
            self.update(0, self.pipe.total_images)
            self.pipe.run(progress_cb=self.update, cancel_event=self.cancel)
            self.snapshot = {**self.snapshot, "state": "cancelled" if self.cancel.is_set() else "done"}
        except Exception as exc:
            cache.clear()
            log.exception("Job %s failed", self.id)
            self.snapshot = {"state": "failed", "error": str(exc)}
        finally:
            # Keep the last status for polling, not the pipeline and its per-image results.
            self.pipe.log.close()
            self.pipe = None


lock = threading.Lock()
active: Execution | None = None


@app.post("/jobs/{job_id}", status_code=202)
def start(job_id: str):
    global active
    with lock:
        if active and (active.id == job_id or active.snapshot["state"] in ("prepare", "running")):
            raise HTTPException(409, "Worker busy")
        job, folder, images, gt = load_job(job_id)
        if job["status"] != "running" or (folder / "summary.json").exists():
            raise HTTPException(409, "Job not ready")
        cfg = job["config"]
        meta = job.get("model_meta") or {}
        dynamic = meta.get("image_id")
        runner = None
        if dynamic:
            if (os.getenv("M25_IMAGE_SIMULATION") != "1" or cfg["framework"] != "external"
                    or not re.fullmatch("[a-f0-9]{16}", dynamic) or job["model"] != f"managed-{dynamic}.api"):
                raise HTTPException(403, "Invalid mock model")
            port = int(os.getenv("M25_MANAGER_PORT", "9010"))
            try:
                lease = httpx.post(f"http://127.0.0.1:{port}/runtimes/{job_id}/connect",
                                   headers={"X-Manager-Key": os.environ["M25_MANAGER_KEY"]},
                                   trust_env=False, timeout=5).raise_for_status().json()
                if lease["digest"] != meta["sha256"] or lease["image_id"] != dynamic:
                    raise ValueError("Digest mismatch")
                runner = ExternalAPIRunner(None, None, port=lease["port"], token=lease["token"])
                runner.runtime_device = "docker" if lease.get("docker") else "simulation"
                if runner.names != meta["classes"]:
                    raise ValueError("Class mismatch")
                runner.names = normalize_names(runner.names)
            except Exception:
                raise HTTPException(409, "Runtime unavailable or metadata changed") from None
            path = job["model"]
        else:
            path = checkpoint(job["model"], cfg["framework"], job["model_path"] != job["model"])
            if cfg["framework"] == "external" and hashlib.sha256(Path(path).read_bytes()).hexdigest() != meta["sha256"]:
                raise HTTPException(409, "Endpoint changed")
        pipe = PreLabelPipeline(PipelineConfig(
            model_path=path, input_path=images, output_dir=folder, gt_path=gt,
            gt_skip_missing=cfg["skip_missing_gt"], class_map=cfg.get("class_map"),
            classes=cfg.get("classes"), framework=cfg["framework"], device=cfg["device"],
            correction_iou=cfg["correction_iou"], conf_threshold=cfg["conf_threshold"],
            eval_conf=cfg["eval_conf"], iou_threshold=cfg["iou_threshold"]))
        pipe.cache = cache
        pipe.model = runner
        active = Execution(job_id, pipe, meta.get("sha256") if cfg["framework"] == "external" and not dynamic else None)
        threading.Thread(target=active.run, daemon=True, name="prelabel").start()
        return {"prelabel": pipe.prelabel_dir.name, "preview": pipe.preview_dir.name,
                "output_subdir": pipe.output_dir.name, "log": pipe.log_path.name}


def current(job_id):
    with lock:
        if not active or active.id != job_id:
            raise HTTPException(404, "Job not active in this worker")
        return active


@app.get("/jobs/{job_id}")
def status(job_id: str):
    job = current(job_id)
    job.last_poll = time.monotonic()
    return job.snapshot


@app.post("/jobs/{job_id}/cancel")
def cancel(job_id: str):
    current(job_id).cancel.set()
    return {"ok": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    from urllib.parse import urlsplit
    parser.add_argument("--port", type=int, default=urlsplit(os.getenv("SANDBOX_URL", "")).port or 9000)
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port, access_log=False)
