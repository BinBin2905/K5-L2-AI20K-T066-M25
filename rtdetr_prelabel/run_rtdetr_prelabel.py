import csv
import json
import random
import time
from pathlib import Path
import cv2
from ultralytics import RTDETR

# Cấu hình đường dẫn và tham số test
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(r"D:\bdd100k_-images-100k-DatasetNinja\val")
MODEL_NAME = "rtdetr-l"
MODEL_WEIGHTS = "rtdetr-l.pt"
PREVIEW_DIR = BASE_DIR / "rtdetr-l_prelable_preview"
SAMPLE_SIZE = 50  # Đổi thành 1000 khi đã test ổn
SEED = 42
CONF_THRESHOLD = 0.25


def main():
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    image_exts = {".jpg", ".jpeg", ".png"}
    all_images = [p for p in DATA_DIR.rglob("*") if p.suffix.lower() in image_exts]
    if not all_images:
        raise FileNotFoundError(f"Không tìm thấy ảnh nào trong {DATA_DIR}")

    random.seed(SEED)
    sampled_images = random.sample(all_images, k=min(SAMPLE_SIZE, len(all_images)))

    model = RTDETR(MODEL_WEIGHTS)

    records = []
    total_infer_ms = 0.0
    total_boxes = 0

    for idx, img_path in enumerate(sampled_images, start=1):
        t0 = time.perf_counter()
        results = model.predict(source=str(img_path), conf=CONF_THRESHOLD, verbose=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        total_infer_ms += elapsed_ms

        res = results[0]
        num_boxes = len(res.boxes) if res.boxes is not None else 0
        total_boxes += num_boxes

        annotated_img = res.plot()
        out_img_path = PREVIEW_DIR / img_path.name
        cv2.imwrite(str(out_img_path), annotated_img)

        records.append({
            "index": idx,
            "image_name": img_path.name,
            "num_detections": num_boxes,
            "inference_time_ms": round(elapsed_ms, 2),
            "preview_path": str(out_img_path.resolve()),
        })

        if idx % 10 == 0 or idx == len(sampled_images):
            print(f"Đã xử lý {idx}/{len(sampled_images)} ảnh...")

    avg_latency_ms = total_infer_ms / len(sampled_images)
    summary = {
        "model_name": MODEL_NAME,
        "weights": MODEL_WEIGHTS,
        "dataset_source": str(DATA_DIR),
        "sample_count": len(sampled_images),
        "seed": SEED,
        "conf_threshold": CONF_THRESHOLD,
        "total_detections": total_boxes,
        "avg_detections_per_image": round(total_boxes / len(sampled_images), 2),
        "total_inference_time_ms": round(total_infer_ms, 2),
        "avg_latency_ms_per_image": round(avg_latency_ms, 2),
        "approx_fps": round(1000.0 / avg_latency_ms, 2) if avg_latency_ms > 0 else 0.0,
        "preview_folder": str(PREVIEW_DIR.resolve()),
    }

    summary_path = BASE_DIR / "prelabel_summary.json"
    per_image_path = BASE_DIR / "prelabel_per_image.csv"

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    with open(per_image_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)

    print("Hoàn tất pre-label!")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()