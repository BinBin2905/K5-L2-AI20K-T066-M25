"""Trusted deterministic fixture. No weights, plugins or archive input."""
import io
import secrets

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from PIL import Image


def model_api(token):
    def authenticate(authorization: str = Header("")):
        if not secrets.compare_digest(authorization, f"Bearer {token}"):
            raise HTTPException(401)

    app = FastAPI(dependencies=[Depends(authenticate)], openapi_url=None)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/classes")
    def classes():
        return {"classes": {"0": "person"}}

    @app.post("/predict")
    def predict(image: UploadFile = File(), conf: float = Form(), iou: float = Form()):
        with Image.open(io.BytesIO(image.file.read())) as img:
            w, h = img.size
            found = img.convert("L").getextrema()[1] > 0 and conf <= .99
        box = {"bbox": [.1*w, .2*h, .9*w, .8*h], "confidence": .99, "class_id": 0}
        return {"predictions": [box] if found else []}

    return app
