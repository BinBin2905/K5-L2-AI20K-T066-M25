from types import SimpleNamespace

import cv2
import numpy as np
import torch

from config import PipelineConfig
from pipeline import PreLabelPipeline


def test_gt_ids_in_predictions_metrics_and_export(tmp_path, monkeypatch):
    images = tmp_path / "images"
    gt = tmp_path / "gt"
    images.mkdir()
    gt.mkdir()
    cv2.imwrite(str(images / "one.jpg"), np.zeros((40, 80, 3), np.uint8))
    (gt / "classes.txt").write_text("helmet\npedestrian\ncar\n")
    (gt / "one.txt").write_text("1 0.5 0.5 0.5 0.5\n")
    cfg = PipelineConfig("fake.pt", images, tmp_path / "out", gt_path=gt,
                         classes=["pedestrian", "car"], class_map={"pedestrian": 0},
                         device="cpu")
    pipeline = PreLabelPipeline(cfg)
    boxes = torch.tensor([[10., 10., 30., 30., 0.9, 0]])
    model = SimpleNamespace(names={0: "person", 2: "car"},
                            predict=lambda *args, **kwargs: (boxes, None))
    monkeypatch.setattr(pipeline, "_load_model", lambda: setattr(pipeline, "model", model))
    pipeline.prepare()
    result = pipeline._process_one(images / "one.jpg")
    assert pipeline.model_to_gt == {0: 1, 2: 2}
    assert result["preds_all"]["labels"].tolist() == result["target"]["labels"].tolist() == [1]
    assert result["target"]["boxes"].tolist() == [[20, 10, 60, 30]]
    assert (pipeline.prelabel_dir / "one.txt").read_text().split() == ["1", "0.250000", "0.500000", "0.250000", "0.500000"]
    assert (pipeline.prelabel_dir / "classes.txt").read_text().splitlines() == ["helmet", "pedestrian", "car"]


def test_scoped_mapping():
    import pytest
    from gt_loader import map_classes_to_model

    names = ["person", "pedestrian", "bus"]
    model = {0: "person", 1: "bus"}
    assert map_classes_to_model(names, model, {"pedestrian": 0}, {1, 2}) == {1: 0, 2: 1}
    for mapping in ({"pedestrian": 0}, {"person": 9}, {"other": 0}, {"person": False}):
        with pytest.raises(ValueError):
            map_classes_to_model(names, model, mapping)
