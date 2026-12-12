"""Detector adapters. BGR uint8 input, pixel xyxy/score/model id output."""
import ast
import json
import tempfile
import threading
import zipfile
from pathlib import Path

import cv2
import numpy as np
import torch

from prediction_sources import ExternalAPIRunner, PredictionsRunner


class RunnerError(RuntimeError):
    pass


def rgb_tensor(rgb, device):
    return torch.from_numpy(rgb).permute(2, 0, 1).to(device).float() / 255


class UltralyticsRunner:
    hint = "Chọn khi dùng trực tiếp file .pt của Ultralytics, ví dụ yolo26x.pt."
    benefit = "Giữ cách xử lý ảnh và dự đoán gốc, không cần chuyển đổi model."
    limitation = "File .pt phải tương thích Ultralytics. Với RT-DETR, tên file cần chứa rtdetr."
    label = "Ultralytics · YOLO / RT-DETR"

    def __init__(self, path, device):
        from ultralytics import RTDETR, YOLO
        loader = RTDETR if "rtdetr" in Path(path).name.lower() else YOLO
        self.net = loader(path).to(device)
        self.device = device
        self.names = self.net.names

    def predict(self, img, conf, iou):
        result = self.net.predict(
            img, conf=conf, iou=iou, device=self.device, verbose=False, save=False,
            project=str(Path(tempfile.gettempdir()) / "prelabel_infer"),
            name="predict", exist_ok=True)[0]
        b = result.boxes
        return torch.cat((b.xyxy, b.conf[:, None], b.cls[:, None]), 1).cpu(), result.speed


class ONNXRunner:
    hint = "Chọn cho YOLO26 detect đã xuất sang ONNX với end2end=False và có danh sách lớp names."
    benefit = "Chạy cùng bản export trên CPU hoặc GPU NVIDIA qua ONNX Runtime."
    limitation = "Chỉ hỗ trợ FP32 raw, mỗi lượt một ảnh 640 × 640. Cách đệm ảnh có thể làm kết quả khác bản .pt."
    label = "ONNX Runtime · YOLO26"
    suffix = ".onnx"

    def __init__(self, path, device):
        import onnxruntime as ort
        providers = ["CPUExecutionProvider"]
        if device.startswith("cuda") and "CUDAExecutionProvider" in ort.get_available_providers():
            providers.insert(0, ("CUDAExecutionProvider", {
                "device_id": torch.device(device).index or 0,
                "cudnn_conv_algo_search": "HEURISTIC", "use_tf32": "0",
            }))
        self.session = ort.InferenceSession(path, providers=providers)
        self.device = device if "CUDAExecutionProvider" in self.session.get_providers() else "cpu"
        if self.device != device:
            self.fallback = "ONNX CUDAExecutionProvider unavailable"
        self.session.disable_fallback()
        meta = self.session.get_modelmeta().custom_metadata_map
        self.names = self.read_metadata(meta)
        self.input, = self.session.get_inputs()
        output, = self.session.get_outputs()
        if (self.input.type != "tensor(float)" or self.input.shape != [1, 3, 640, 640]
                or output.shape != [1, 4 + len(self.names), 8400]):
            raise ValueError("Expected FP32 640x640 and raw [1,4+classes,8400]")

    @staticmethod
    def read_metadata(meta):
        if meta.get("task") != "detect" or meta.get("end2end") != "False" or "YOLO26" not in meta.get("description", ""):
            raise ValueError("Expected YOLO26 detect export with end2end=False")
        names = ast.literal_eval(meta["names"])
        if set(names) != set(range(len(names))):
            raise ValueError("Expected contiguous YOLO IDs from zero")
        return normalize_names(names)

    def predict(self, img, conf, iou):
        from torchvision.ops import batched_nms
        h, w = img.shape[:2]
        scale = 640 / max(h, w)
        nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
        x, y = (640 - nw) // 2, (640 - nh) // 2
        padded = np.full((640, 640, 3), 114, dtype=np.uint8)
        padded[y:y+nh, x:x+nw] = cv2.resize(img, (nw, nh))
        batch = padded[None, :, :, ::-1].transpose(0, 3, 1, 2).astype(np.float32) / 255
        raw, = self.session.run(None, {self.input.name: batch})
        if not np.isfinite(raw).all():
            raise ValueError("Non-finite ONNX output")
        pred = torch.from_numpy(raw[0].T)
        scores, ids = pred[:, 4:].max(1)
        keep = scores > conf
        center, half = pred[keep, :2], pred[keep, 2:4] / 2
        boxes = torch.cat((center - half, center + half), 1)
        scores, ids = scores[keep], ids[keep]
        idx = batched_nms(boxes, scores, ids, iou)[:300]
        boxes = (boxes[idx] - boxes.new_tensor([x, y, x, y])) / scale
        boxes[:, ::2].clamp_(0, w)
        boxes[:, 1::2].clamp_(0, h)
        return torch.cat((boxes, scores[idx, None], ids[idx, None]), 1), None


class TorchvisionRunner:
    hint = "Chọn khi đã huấn luyện Faster R-CNN ResNet50 FPN v1 bằng Torchvision."
    benefit = "Nạp trực tiếp trọng số PyTorch và dùng danh sách lớp riêng."
    limitation = "Checkpoint cần state_dict và names khớp kiến trúc v1. Không thêm lớp nền vào names."
    label = "Torchvision · Faster R-CNN"

    def __init__(self, path, device):
        from torchvision.models.detection import fasterrcnn_resnet50_fpn
        data = torch.load(path, map_location="cpu", weights_only=True)
        self.names = data["names"]
        if not isinstance(self.names, list):
            raise ValueError("Expected foreground names list")
        self.net = fasterrcnn_resnet50_fpn(weights=None, weights_backbone=None,
                                          num_classes=len(self.names) + 1)
        self.net.load_state_dict(data["state_dict"])
        self.net.to(device).eval()
        self.device = device

    def predict(self, img, conf, iou):
        self.net.roi_heads.score_thresh = conf
        self.net.roi_heads.nms_thresh = iou
        out, = self.net([rgb_tensor(img[:, :, ::-1].copy(), self.device)])
        return torch.cat((out["boxes"], out["scores"][:, None],
                          out["labels"][:, None] - 1), 1).cpu(), None


class CustomRunner:
    hint = "Chọn khi đã xuất model riêng thành TorchScript .pt kèm names.json."
    benefit = "Chạy trực tiếp trong tiến trình Python."
    limitation = "Model phải tự lọc box trùng và trả mỗi box theo thứ tự x1, y1, x2, y2, điểm, ID."
    label = "Custom · TorchScript Nx6"

    def __init__(self, path, device):
        extra = {"names.json": ""}
        self.net = torch.jit.load(path, map_location=device, _extra_files=extra).eval()
        self.names = json.loads(extra["names.json"])
        self.device = device

    def predict(self, img, conf, iou):
        tensor = rgb_tensor(img[:, :, ::-1].copy(), self.device)
        return self.net(tensor[None]).cpu(), None


RUNNERS = {"ultralytics": UltralyticsRunner, "onnx": ONNXRunner,
           "torchvision": TorchvisionRunner, "custom": CustomRunner,
           "predictions": PredictionsRunner, "external": ExternalAPIRunner}


def runner_suffix(framework):
    return getattr(RUNNERS[framework], "suffix", ".pt")


def normalize_names(names):
    if not isinstance(names, (dict, list)):
        raise ValueError("Invalid model names")
    items = names.items() if isinstance(names, dict) else enumerate(names)
    result = {int(k): v.strip() for k, v in items}
    if not result or min(result) < 0 or len(names) != len(result) or not all(result.values()):
        raise ValueError("Invalid model names")
    return result


def read_names(framework, path):
    if framework == "custom":
        with zipfile.ZipFile(path) as archive:
            entry, = [i for i in archive.infolist() if i.filename.endswith("/extra/names.json")]
            if entry.file_size > 1024 * 1024:
                raise ValueError("names.json too large")
            return normalize_names(json.loads(archive.read(entry)))
    if framework == "torchvision":
        return normalize_names(torch.load(path, map_location="meta", weights_only=True)["names"])
    if framework == "onnx":
        try:
            import onnx
        except ImportError:
            pass
        else:
            model = onnx.load(path, load_external_data=False)
            meta = {p.key: p.value for p in model.metadata_props}
            return ONNXRunner.read_metadata(meta)
    return load_runner(framework, path, "cpu").names


def load_runner(framework, path, device):
    if framework not in RUNNERS or Path(path).suffix != runner_suffix(framework):
        raise ValueError(f"Incompatible runner {framework} for {path}")
    runner = RUNNERS[framework](str(path), device)
    runner.names = normalize_names(runner.names)
    return runner


def file_version(path):
    file = Path(path)
    if not file.is_file():
        return None
    stat = file.stat()
    return stat.st_mtime_ns, stat.st_size, stat.st_ino


class RunnerCache:
    """Single owner: the sequential job worker."""
    def __init__(self):
        self.key = self.runner = None
        self._prepared = None
        self._lock = threading.Lock()

    def prepare_names(self, framework, path, version):
        # Hand off one cold CPU load to the worker. Never share an active predictor.
        runner = load_runner(framework, path, "cpu")
        with self._lock:
            self._prepared = ((framework, path, version), runner)
        return runner.names

    def clear(self):
        self.key = self.runner = None

    def get(self, framework, path, device):
        source = (framework, path, file_version(path))
        key = (source, device)
        if key == self.key:
            return self.runner, True
        self.clear()
        with self._lock:
            if self._prepared and self._prepared[0] == source:
                self.runner = self._prepared[1]
                self._prepared = None
        if self.runner is None:
            self.runner = load_runner(framework, path, device)
        elif self.runner.device != device:
            self.runner.net.to(device)
            self.runner.device = device
        self.key = key if getattr(self.runner, "device", device) == device else None
        return self.runner, False


@torch.inference_mode()
def detect(runner, img, conf, iou, image_name=None):
    try:
        if isinstance(runner, PredictionsRunner):
            rows, speed = runner.predict_image(image_name, img)
        else:
            rows, speed = runner.predict(img, conf, iou)
        if rows.ndim != 2 or rows.shape[1] != 6 or not torch.isfinite(rows).all():
            raise ValueError("Expected finite Nx6 xyxy,score,id")
        boxes, scores, ids = rows[:, :4], rows[:, 4], rows[:, 5]
        h, w = img.shape[:2]
        limits = boxes.new_tensor([w, h])
        # RT-DETR can predict partly outside the frame. Preserve its raw IoUs.
        if isinstance(runner, UltralyticsRunner):
            outside = (boxes[:, 2:] < 0).any() or (boxes[:, :2] > limits).any()
        else:
            outside = (boxes[:, :2] < 0).any() or (boxes[:, 2:] > limits).any()
        if (outside
                or (boxes[:, :2] > boxes[:, 2:]).any() or ((scores < 0) | (scores > 1)).any()
                or not set(ids.tolist()).issubset(runner.names)):
            raise ValueError("Invalid pixel box, confidence or class ID")
        keep = scores >= conf
        return {"boxes": boxes[keep].float(), "scores": scores[keep].float(),
                "labels": ids[keep].long()}, speed
    except Exception as exc:
        raise RunnerError(f"{type(runner).__name__}: {exc}") from exc
