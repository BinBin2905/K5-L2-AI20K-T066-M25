"""Trusted deterministic fixture. No weights, plugins or archive input."""
import base64
import io
import json
import os
import secrets

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from PIL import Image


def infer(data, conf, iou):
    with Image.open(io.BytesIO(data)) as img:
        w, h = img.size
        found = img.convert("L").getextrema()[1] > 0 and conf <= .99
    box = {"bbox": [.1*w, .2*h, .9*w, .8*h], "confidence": .99, "class_id": 0}
    return {"predictions": [box] if found else []}


def model_api(token, predict_image=infer, *, classes=None):
    def authenticate(authorization: str = Header("")):
        if not secrets.compare_digest(authorization, f"Bearer {token}"):
            raise HTTPException(401)

    app = FastAPI(dependencies=[Depends(authenticate)], openapi_url=None)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/classes")
    def get_classes():
        return {"classes": classes or {"0": "person", "1": "car", "2": "bike"}}

    @app.post("/predict")
    def predict(image: UploadFile = File(), conf: float = Form(), iou: float = Form()):
        return predict_image(image.file.read(), conf, iou)

    return app


def create_app():
    return model_api(os.environ["M25_DEMO_TOKEN"])


def serve_stdio(predict):
    # Private stdio protocol. The container needs neither a network nor a host mount.
    import signal
    import sys

    signal.alarm(1800)
    for line in sys.stdin.buffer:
        data, conf, iou = json.loads(line)
        print(json.dumps(predict(base64.b64decode(data, validate=True), conf, iou)), flush=True)


if __name__ == "__main__":
    serve_stdio(infer)
