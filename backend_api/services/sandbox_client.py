"""Transport for the private worker. Only IDs, relative names and metadata cross HTTP."""
from __future__ import annotations

import time
from pathlib import Path

import httpx

from backend_api.core import ApiError
from backend_api.m25_env import origin


class SandboxClient:
    def __init__(self, key="SANDBOX_URL"):
        self.http = httpx.Client(base_url=origin(key).geturl(), trust_env=False,
                                 headers={"X-M25-Client": "backend"}, timeout=httpx.Timeout(15, connect=3))

    def request(self, path, data=None, *, timeout=15, error="invalid_params"):
        try:
            request = self.http.build_request("GET" if data is None else "POST", path, json=data,
                                              timeout=httpx.Timeout(timeout, connect=3))
            response = self.http.send(request)
            result = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ApiError(503, "sandbox_unavailable", f"Không kết nối được Prelabel Sandbox: {exc}") from exc
        if not response.is_success:
            detail = str(result.get("detail", "Sandbox error")) if isinstance(result, dict) else "Invalid worker response"
            if error == "invalid_params" and response.status_code >= 500:
                error = "sandbox_failed"
            raise ApiError(response.status_code, error, detail)
        return result

    def profiles(self):
        return self.request("/runners")

    def names(self, framework, path):
        file = Path(path)
        result = self.request("/models/inspect", {"framework": framework, "name": file.name,
                                                 "uploaded": file.is_absolute()}, timeout=600)
        return {int(k): v for k, v in result.items()}

    def mapping(self, labels, names, classes, *, resolve=False, overrides=None):
        return self.request("/mapping", dict(labels=labels, names=names, classes=classes,
                                             resolve=resolve, overrides=overrides))

    def convert(self, *, uploads, source, format, images, uid, geometry, classes_file):
        relative = source.relative_to(uploads)
        return self.request("/convert", {
            "source": relative.as_posix(), "format": format, "output_id": uid,
            "images_id": images.name if images else None, "geometry": geometry,
            "classes_file": classes_file.relative_to(uploads / relative.parts[0]).as_posix() if classes_file else None,
        }, timeout=1800, error="convert_failed")

    def preview(self, job_id):
        self.request(f"/jobs/{job_id}/preview", {}, timeout=620, error="preview_failed")

    def run(self, job_id, cancel_event, on_start, on_progress, *, heartbeat=None):
        path = f"/jobs/{job_id}"
        paths = self.request(path, {})
        sent = False
        last = None
        try:
            on_start(paths)
            while True:
                if cancel_event.is_set() and not sent:
                    self.request(path + "/cancel", {})
                    sent = True
                if heartbeat and not sent:
                    heartbeat()
                snapshot = self.request(path)
                state = snapshot["state"]
                if state not in {"prepare", "running", "done", "cancelled", "failed"}:
                    raise RuntimeError(f"Unexpected worker state: {state}")
                if state == "failed":
                    raise RuntimeError(snapshot["error"])
                if state != "prepare":
                    if last is None:
                        # A short job may finish before the first poll.
                        on_progress(0, snapshot["total"], {}, snapshot.get("fallback"))
                        last = 0
                    if last != snapshot["done"]:
                        last = snapshot["done"]
                        on_progress(last, snapshot["total"], snapshot["counters"], None)
                    if state in ("done", "cancelled"):
                        return state
                if sent:
                    time.sleep(.2)
                else:
                    cancel_event.wait(.2)
        except Exception:
            if not sent:
                try:
                    self.request(path + "/cancel", {})
                except ApiError:
                    pass
            raise


sandbox = SandboxClient()
