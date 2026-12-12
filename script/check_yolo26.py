"""Run from repository root after exporting the same checkpoint to ONNX."""
import json
import logging
import subprocess
from functools import partial
import numpy as np
import sys
import shutil
import tempfile
from pathlib import Path

import cv2
import torch
from config import PipelineConfig
from pipeline import PreLabelPipeline
from runners import detect


def check_docker(root, pt):
    results = []
    for device, flags in (("cuda", ["--gpus", "all"]), ("cpu", [])):
        out = root / device
        out.mkdir()
        subprocess.run([
            "docker", "run", "--rm", "--network=none", "--pull=never", *flags,
            "-v", f"{pt.resolve()}:/models/yolo26x.pt:ro",
            "-v", f"{root / 'images'}:/images:ro", "-v", f"{root / 'gt'}:/gt:ro",
            "-v", f"{out}:/output", "m25-yolo26x:cuda",
            "--model", "/models/yolo26x.pt", "--input", "/images", "--gt", "/gt",
            "--ann-format", "datasetninja", "--classes", "car", "--output", "/output",
            "--device", "cuda",
        ], check=True)
        summary = json.loads((out / "summary.json").read_text(encoding="utf8"))
        assert summary["actual_device"].startswith(device)
        assert bool(summary["fallback"]) == (device == "cpu")
        assert summary["processed_images"] == 5 and summary["failed_images"] == 0
        print("Docker", device, summary["mAP"], summary["mAP_50"], summary["latency_ms"])
        results.append(summary)
    for metric in ("mAP", "mAP_50", "correction_rate"):
        assert abs(results[0][metric] - results[1][metric]) <= .001


def check(root, pt, device="cpu"):
    images = root / "images"
    gt = root / "gt"
    images.mkdir()
    gt.mkdir()
    for image in sorted(Path("images").glob("*.jpg"))[:5]:
        shutil.copy(image, images)
        shutil.copy(Path("gt") / (image.name + ".json"), gt)
    if device == "docker":
        return check_docker(root, pt)
    pipes = []
    for framework, path in [("ultralytics", pt), ("onnx", pt.with_suffix(".onnx"))]:
        cfg = PipelineConfig(str(path), images, root / framework, framework=framework,
                             device=device, gt_path=gt, ann_format="datasetninja",
                             classes=["car"], categories=["car"])
        pipe = PreLabelPipeline(cfg)
        pipe.prepare()
        print(framework, pipe.device, pipe.fallback)
        assert pipe.device == device
        summary = pipe.run()
        print(framework, summary["runner_load_ms"], summary["latency_ms"])
        print(framework, summary["mAP"], summary["mAP_50"], summary["processed_images"])
        assert summary["mAP"] is not None and summary["processed_images"] == 5
        pipes.append(pipe)
    a, b = [p.model for p in pipes]
    assert a.names == b.names
    a.net.predict = partial(a.net.predict, rect=False)
    aligned = pipes[0].run()
    print("square PT", aligned["mAP"], aligned["mAP_50"])
    for metric in ("mAP", "mAP_50"):
        assert abs(aligned[metric] - summary[metric]) <= .001
    samples = [(file.name, cv2.imread(str(file))) for file in sorted(images.iterdir())]
    samples.extend([("portrait", cv2.rotate(samples[0][1], cv2.ROTATE_90_CLOCKWISE)),
                    ("empty", np.zeros((480, 640, 3), dtype=np.uint8))])
    for name, img in samples:
        ref = a.net.predict(img, rect=False, conf=.25, iou=.7, verbose=False)[0].boxes
        out, _ = detect(b, img, .25, .7)
        print(name, len(ref), len(out["boxes"]))
        torch.testing.assert_close(out["labels"], ref.cls.long().cpu())
        torch.testing.assert_close(out["scores"], ref.conf.cpu(), atol=.001, rtol=0)
        torch.testing.assert_close(out["boxes"], ref.xyxy.cpu(), atol=.1, rtol=0)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        try:
            check(Path(tmp), Path(sys.argv[1]), *sys.argv[2:])
        finally:
            logging.shutdown()
