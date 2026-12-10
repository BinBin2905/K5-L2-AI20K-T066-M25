import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from yolo26m_prelabel.eval_yolo26m_prelabel_metrics import evaluate_cached_predictions
from yolo26m_prelabel import run_yolo26m_prelabel as prelabel_runner


def test_prelabel_writes_predictions_consumed_by_metrics(tmp_path: Path, monkeypatch):
    class FakeBoxes:
        xyxy = np.array([[10.0, 10.0, 50.0, 50.0]])
        cls = np.array([2.0])
        conf = np.array([0.9])

        def __len__(self):
            return len(self.xyxy)

    class FakeResult:
        boxes = FakeBoxes()
        orig_shape = (100, 100)

        def plot(self):
            return np.zeros((100, 100, 3), dtype=np.uint8)

    class FakeYOLO:
        names = {2: "person"}

        def __init__(self, _model_path):
            pass

        def predict(self, **_kwargs):
            return [FakeResult()]

    images_dir = tmp_path / "images"
    images_dir.mkdir()
    (images_dir / "scene.jpg").write_bytes(b"test")
    monkeypatch.setattr(prelabel_runner, "YOLO", FakeYOLO)
    monkeypatch.setattr(prelabel_runner, "DATA_DIR", images_dir)
    monkeypatch.setattr(prelabel_runner, "PREVIEW_DIR", tmp_path / "preview")
    monkeypatch.setattr(prelabel_runner, "PRELABEL_DIR", tmp_path / "prelabel")
    monkeypatch.setattr(prelabel_runner, "BASE_DIR", tmp_path)
    monkeypatch.setattr(prelabel_runner, "WARMUP_RUNS", 0)
    monkeypatch.setattr(prelabel_runner, "SAMPLE_SIZE", 1)

    ann_dir = tmp_path / "ann"
    ann_dir.mkdir()
    (ann_dir / "scene.jpg.json").write_text(json.dumps({
        "objects": [{
            "classTitle": "person",
            "geometryType": "rectangle",
            "points": {"exterior": [[10, 10], [50, 50]]},
        }],
    }), encoding="utf-8")

    prelabel_runner.main()
    report = evaluate_cached_predictions(tmp_path / "prelabel_predictions.json", ann_dir)

    assert (tmp_path / "prelabel" / "scene.txt").is_file()
    assert report["mAP_50"] == 1.0
    assert report["class_mapping"]["stop sign"] == "traffic sign"
    assert report["GT_boxes_per_class"] == {"pedestrian": 1}
    assert report["TP_matched"] == 1


def test_metrics_evaluate_saved_prelabels_without_model_inference(tmp_path: Path):
    ann_dir = tmp_path / "ann"
    ann_dir.mkdir()
    (ann_dir / "scene.jpg.json").write_text(json.dumps({
        "objects": [{
            "classTitle": "person",
            "geometryType": "rectangle",
            "points": {"exterior": [[10, 10], [50, 50]]},
        }],
    }), encoding="utf-8")

    predictions_file = tmp_path / "prelabel_predictions.json"
    predictions_file.write_text(json.dumps({
        "weights": "yolo26m.pt",
        "conf_threshold": 0.25,
        "images": [{
            "image_name": "scene.jpg",
            "relative_path": "scene.jpg",
            "inference_time_ms": 12.5,
            "detections": [{
                "class_id": 2,
                "class_name": "person",
                "confidence": 0.9,
                "box_xyxy": [10, 10, 50, 50],
            }],
        }],
    }), encoding="utf-8")

    report = evaluate_cached_predictions(predictions_file, ann_dir)

    assert report["model"] == "yolo26m.pt"
    assert report["sample_size"] == 1
    assert report["avg_latency_ms"] == 12.5
    assert report["mAP_50"] == 1.0
    assert report["GT_boxes_per_class"] == {"pedestrian": 1}
    assert report["TP_matched"] == 1
    assert report["FP_to_delete_or_fix"] == 0
    assert report["FN_to_add"] == 0
