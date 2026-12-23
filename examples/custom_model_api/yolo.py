"""Local person-only adapter for a trusted COCO checkpoint."""
import io
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path

from PIL import Image

from .server import model_api, serve_stdio


def load_predictor():
    from ultralytics import YOLO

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

    return predict


def create_app():
    return model_api(os.environ["M25_DEMO_TOKEN"], load_predictor(), classes={"0": "person"})


if __name__ == "__main__":
    # Reserve stdout for the manager's JSON lines, including during first inference.
    with redirect_stdout(sys.stderr):
        predictor = load_predictor()
    serve_stdio(predictor)
