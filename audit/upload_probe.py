"""Upload synthetic data over localhost and poll read endpoints concurrently."""
import asyncio
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter
import zipfile

import httpx
from PIL import Image

ROOT = Path(__file__).resolve().parent
TEMP = ROOT / "tmp"
TEMP.mkdir(exist_ok=True)
sys.path.append(str(ROOT.parent))
from backend_api.m25_env import origin

PROBE = origin("UPLOAD_PROBE_URL")
if PROBE.hostname not in {"localhost", "127.0.0.1"} or PROBE.port == origin("VITE_API_URL").port:
    raise ValueError("Use a separate loopback port for UPLOAD_PROBE_URL")


def fixtures():
    buf = io.BytesIO()
    Image.frombytes("RGB", (640, 640), os.urandom(640 * 640 * 3)).save(buf, "JPEG", quality=95)
    image = buf.getvalue()
    images = TEMP / "images.zip"
    gt = TEMP / "gt.zip"
    model = TEMP / "fixture.pt"
    if not images.exists():
        with zipfile.ZipFile(images, "w") as z:
            for i in range((150 * 1024**2) // len(image)):
                z.writestr(f"{i}.jpg", image)
    if not gt.exists():
        label = {"objects": [{"geometryType": "rectangle", "classTitle": "object",
                              "points": {"exterior": [[2, 2], [20, 20]]}}]}
        with zipfile.ZipFile(gt, "w") as z:
            with zipfile.ZipFile(images) as source:
                for name in source.namelist():
                    z.writestr(f"{name}.json", json.dumps(label))
    if not model.exists():
        with model.open("wb") as f:
            f.truncate(300 * 1024**2)
    return images, gt, model


async def probe(label):
    images, gt, model = fixtures()
    env = dict(os.environ, WORKSPACE=str(TEMP / label), PYTHONASYNCIODEBUG="1")
    with (TEMP / f"{label}.log").open("w", encoding="utf-8") as log:
        server = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend_api.main:app",
                                   "--host", PROBE.hostname, "--port", str(PROBE.port)],
                                  cwd=ROOT.parent, env=env, stdout=log, stderr=log)
        try:
            async with httpx.AsyncClient(base_url=PROBE.geturl(), timeout=120) as c:
                for _ in range(150):
                    try:
                        if (await c.get("/health")).is_success:
                            break
                    except httpx.ConnectError:
                        await asyncio.sleep(.1)
                else:
                    raise RuntimeError("uvicorn startup failed")

                async def run(name, path, **args):
                    start = perf_counter()
                    task = asyncio.create_task(c.post(path, **args))
                    timings = {"/health": [], "/jobs": []}

                    async def poll(url):
                        while not task.done():
                            t = perf_counter()
                            (await c.get(url)).raise_for_status()
                            timings[url].append(round(1000 * (perf_counter() - t), 1))
                            await asyncio.sleep(.025)

                    response, *_ = await asyncio.gather(task, *(poll(url) for url in timings))
                    print(json.dumps(dict(
                        case=name, status=response.status_code, seconds=round(perf_counter() - start, 3),
                        max_ms={url: max(samples, default=None) for url, samples in timings.items()},
                        samples={url: len(samples) for url, samples in timings.items()},
                        detail=response.json() if response.is_error else None,
                    ), ensure_ascii=True), flush=True)
                    return response

                with images.open("rb") as f:
                    response = await run("images_zip", "/uploads", data={"kind": "images"},
                                         files={"files": ("images.zip", f)})
                await run("loose_2000", "/uploads", data={"kind": "images"},
                          files=[("files", (f"{i}.jpg", b"\xff\xd8\xff\xd9")) for i in range(2000)])
                if response.is_success:
                    with gt.open("rb") as f:
                        await run("supervisely_zip", "/uploads", data={
                            "kind": "gt", "linked_upload_id": response.json()["upload_id"],
                            "ann_format": "supervisely",
                        }, files={"files": ("gt.zip", f)})
                with model.open("rb") as f:
                    await run("model_300", "/models", files={"file": ("fixture.pt", f)})
        finally:
            server.terminate()
            server.wait(timeout=15)


if __name__ == "__main__":
    asyncio.run(probe(sys.argv[1]))
