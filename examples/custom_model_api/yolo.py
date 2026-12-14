"""Local person-only adapter for a trusted COCO checkpoint."""
import io
import os
from pathlib import Path

from PIL import Image
from ultralytics import YOLO

from .server import model_api


def create_app():
    path = Path(os.environ["M25_YOLO_WEIGHTS"]).resolve(strict=True)
    model = YOLO(str(path))
    if model.names[0] != "person":
        raise ValueError("Expected class 0 = person")

    def predict(data, conf, iou):
        with Image.open(io.BytesIO(data)) as image:
            result = model.predict(image.convert("RGB"), classes=[0], conf=conf,
                                   iou=iou, verbose=False)[0]
        return {"predictions": [
            {"bbox": row[:4], "confidence": row[4], "class_id": 0}
            for row in result.boxes.data.tolist()
        ]}

    return model_api(os.environ["M25_DEMO_TOKEN"], predict, classes={"0": "person"})
