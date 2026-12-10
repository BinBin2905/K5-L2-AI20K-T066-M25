import csv
import json
import os
import random
import time
from pathlib import Path

import cv2
import torch
import ultralytics
from ultralytics import RTDETR

# ===================== CẤU HÌNH =====================
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("RTDETR_DATA_DIR", r"C:\Users\Admin\Desktop\yolo26m\bdd100k_images\val\img"))
MODEL_NAME = "rtdetr-l"
DEFAULT_WEIGHTS = BASE_DIR / "rtdetr-l.pt"
MODEL_WEIGHTS = os.getenv(
    "RTDETR_WEIGHTS",
    str(DEFAULT_WEIGHTS if DEFAULT_WEIGHTS.is_file() else "rtdetr-l.pt"),
)
PREVIEW_DIR = BASE_DIR / f"{MODEL_NAME}_prelabel_preview"
PRELABEL_DIR = BASE_DIR / f"{MODEL_NAME}_prelabel"
SAMPLE_SIZE = 50  # Đổi thành 1000 khi đã test ổn
SEED = 42
CONF_THRESHOLD = 0.25
IMG_SIZE = 640
WARMUP_RUNS = 3  # chạy khởi động để loại bỏ latency của lần infer đầu
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# ====================================================


def main():
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    PRELABEL_DIR.mkdir(parents=True, exist_ok=True)

    image_exts = {".jpg", ".jpeg", ".png"}
    # Sort before sampling so the same seed produces the same sample.
    all_images = sorted(p for p in DATA_DIR.rglob("*") if p.suffix.lower() in image_exts)
    if not all_images:
        raise FileNotFoundError(f"Không tìm thấy ảnh nào trong {DATA_DIR}")

    random.seed(SEED)
    sampled_images = random.sample(all_images, k=min(SAMPLE_SIZE, len(all_images)))

    model = RTDETR(MODEL_WEIGHTS)

    # Warm-up (không tính vào benchmark)
    for _ in range(WARMUP_RUNS):
        model.predict(source=str(sampled_images[0]), conf=CONF_THRESHOLD,
                      imgsz=IMG_SIZE, device=DEVICE, verbose=False)

    records = []
    predictions = []
    total_infer_ms = 0.0
    total_boxes = 0

    for idx, img_path in enumerate(sampled_images, start=1):
        t0 = time.perf_counter()
        results = model.predict(source=str(img_path), conf=CONF_THRESHOLD,
                                imgsz=IMG_SIZE, device=DEVICE, verbose=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        total_infer_ms += elapsed_ms

        res = results[0]
        num_boxes = len(res.boxes) if res.boxes is not None else 0
        total_boxes += num_boxes

        image_height, image_width = res.orig_shape
        relative_path = img_path.relative_to(DATA_DIR)
        label_path = (PRELABEL_DIR / relative_path).with_suffix(".txt")
        label_path.parent.mkdir(parents=True, exist_ok=True)

        detections = []
        label_lines = []
        if res.boxes is not None:
            for box, class_id, confidence in zip(
                res.boxes.xyxy.tolist(),
                res.boxes.cls.tolist(),
                res.boxes.conf.tolist(),
            ):
                class_id = int(class_id)
                class_name = str(model.names[class_id]).strip().lower()
                x1, y1, x2, y2 = [float(value) for value in box]
                center_x = ((x1 + x2) / 2.0) / image_width
                center_y = ((y1 + y2) / 2.0) / image_height
                width = (x2 - x1) / image_width
                height = (y2 - y1) / image_height
                label_lines.append(
                    f"{class_id} {center_x:.6f} {center_y:.6f} "
                    f"{width:.6f} {height:.6f} {float(confidence):.4f}"
                )
                detections.append({
                    "class_id": class_id,
                    "class_name": class_name,
                    "confidence": float(confidence),
                    "box_xyxy": [x1, y1, x2, y2],
                })

        label_path.write_text("\n".join(label_lines), encoding="utf-8")

        # Lưu ảnh đã vẽ box vào folder <model_name>_prelabel_preview
        annotated_img = res.plot()
        out_img_path = (PREVIEW_DIR / relative_path).with_suffix(".jpg")
        out_img_path.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(out_img_path), annotated_img):
            raise OSError(f"Không thể ghi ảnh preview: {out_img_path}")

        records.append({
            "index": idx,
            "image_name": img_path.name,
            "relative_path": relative_path.as_posix(),
            "num_detections": num_boxes,
            "inference_time_ms": round(elapsed_ms, 2),
            "preview_path": str(out_img_path.resolve()),
        })
        predictions.append({
            "image_name": img_path.name,
            "relative_path": relative_path.as_posix(),
            "image_width": image_width,
            "image_height": image_height,
            "inference_time_ms": round(elapsed_ms, 2),
            "detections": detections,
        })

        if idx % 10 == 0 or idx == len(sampled_images):
            print(f"Đã xử lý {idx}/{len(sampled_images)} ảnh...")

    avg_latency_ms = total_infer_ms / len(sampled_images)
    summary = {
        "model_name": MODEL_NAME,
        "weights": Path(MODEL_WEIGHTS).name,
        "ultralytics_version": ultralytics.__version__,
        "dataset_source": str(DATA_DIR),
        "sample_count": len(sampled_images),
        "seed": SEED,
        "conf_threshold": CONF_THRESHOLD,
        "img_size": IMG_SIZE,
        "device": DEVICE,
        "total_detections": total_boxes,
        "avg_detections_per_image": round(total_boxes / len(sampled_images), 2),
        "total_inference_time_ms": round(total_infer_ms, 2),
        "avg_latency_ms_per_image": round(avg_latency_ms, 2),
        "approx_fps": round(1000.0 / avg_latency_ms, 2) if avg_latency_ms > 0 else 0.0,
        "preview_folder": str(PREVIEW_DIR.resolve()),
        "prelabel_folder": str(PRELABEL_DIR.resolve()),
    }

    summary_path = BASE_DIR / "prelabel_summary.json"
    per_image_path = BASE_DIR / "prelabel_per_image.csv"

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    with open(per_image_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)

    predictions_path = BASE_DIR / "prelabel_predictions.json"
    with open(predictions_path, "w", encoding="utf-8") as f:
        json.dump({
            "model_name": MODEL_NAME,
            "weights": Path(MODEL_WEIGHTS).name,
            "conf_threshold": CONF_THRESHOLD,
            "img_size": IMG_SIZE,
            "device": DEVICE,
            "images": predictions,
        }, f, ensure_ascii=False, indent=2)

    print("Hoàn tất pre-label!")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
