"""Pipeline: pre-label + evaluation, có class filter."""

from __future__ import annotations

import tempfile
import threading
import time
import traceback
from pathlib import Path
from typing import Any, Callable, Optional

import numpy as np
import torch

from runners import RunnerError, detect, load_runner
from config import PipelineConfig
from convert import convert_to_yolo
from gt_loader import YoloGtLoader, resolve_gt_mapping
from metrics import (
    aggregate_matches, compute_map, confusion_matrix_block,
    correction_block, detection_counts, environment_block,
    image_level_block, latency_stats, match_image,
    per_class_block, threshold_sweep_block,
)
from utils import (
    Logger, color_for, draw_box, find_images, read_classes_txt,
    resolve_input, safe_imread, safe_imwrite, write_json,
)

WARMUP_IMAGES = 3


class PreLabelPipeline:
    def __init__(self, cfg: PipelineConfig) -> None:
        self.cfg = cfg
        self.model_name = cfg.model_name()
        self.prelabel_dir = cfg.output_dir / cfg.prelabel_subdir.format(
            model_name=self.model_name)
        self.output_dir = cfg.output_dir / cfg.output_subdir.format(
            model_name=self.model_name)
        self.preview_dir = cfg.output_dir / cfg.preview_subdir.format(
            model_name=self.model_name)
        self.log_path = cfg.output_dir / cfg.log_filename.format(
            model_name=self.model_name)
        self.log = Logger(self.log_path)
        self.errors: list[dict[str, Any]] = []
        self.counters = {"processed": 0, "failed": 0, "missing_gt": 0}
        self.requested_device = self.device = cfg.device
        self.cache = None
        self.cache_hit = False
        self.fallback = None
        self._cancelled = False
        self.model = None
        self.image_paths: list[Path] = []
        self.image_root: Optional[Path] = None
        self.total_images = 0
        self.gt_loader: Optional[YoloGtLoader] = None
        self.missing_gt_count = 0

        # Class sets
        self._target_class_ids: set[int] = set()    # classes prelabel + đánh giá
        self._valid_class_ids: set[int] = set()     # target ∩ GT thực sự có mặt
        self._gt_class_remap: dict[int, int] = {}   # {gt_idx: model_id}
        self.output_names: dict[int, str] = {}
        self.model_to_gt: dict[int, int] = {}
        self.class_resolution: dict[str, Any] = {}
        self._convert_stats: dict = {}

    # ---------------- prepare ----------------
    def prepare(self) -> None:
        self.log.info("Bắt đầu kiểm tra môi trường...")
        self._check_dependencies()
        self._prepare_directories()

        temp = (Path(self.cfg.temp_dir) if self.cfg.temp_dir
                else Path(tempfile.mkdtemp(prefix="prelabel_")))
        image_root = resolve_input(self.cfg.input_path, temp)
        self.image_paths = find_images(image_root)
        self.image_root = image_root
        self.total_images = len(self.image_paths)
        self.log.info(f"Tìm thấy {self.total_images} ảnh trong {image_root}")
        if not self.image_paths:
            raise RuntimeError("Không có ảnh")

        started = time.perf_counter()
        self._load_model()
        if self.cfg.framework == "predictions":
            self.model.validate_images(p.relative_to(image_root).as_posix() for p in self.image_paths)
        self.runner_load_ms = round((time.perf_counter() - started) * 1000, 2)
        if self.cfg.gt_path is None:
            self._resolve_target_classes()
        self._load_or_convert_gt()
        self._scan_gt_classes()

    def _check_dependencies(self) -> None:
        required = {"torch": "torch", "torchvision": "torchvision",
                    "torchmetrics": "torchmetrics[detection]",
                    "cv2": "opencv-python", "numpy": "numpy"}
        missing = [p for m, p in required.items() if not _has(m)]
        if self.cfg.framework == "ultralytics" and not _has("ultralytics"):
            missing.append("ultralytics")
        if missing:
            raise ImportError("Thiếu package: " + ", ".join(missing)
                              + "\nCài: pip install " + " ".join(missing))

    def _prepare_directories(self) -> None:
        for d in (self.prelabel_dir, self.output_dir, self.preview_dir):
            if d.exists():
                self.log.warning(f"Thư mục đã tồn tại: {d}")
            d.mkdir(parents=True, exist_ok=True)

    def _resolve_device(self) -> str:
        req = self.cfg.device
        if req == "mps" and self.cfg.framework == "onnx":
            self.fallback = f"{self.cfg.framework} CPU profile"
        elif req.startswith("cuda") and (not torch.cuda.is_available() or
                (torch.device(req).index or 0) >= torch.cuda.device_count()):
            self.fallback = "CUDA unavailable"
        elif req == "mps" and not torch.backends.mps.is_available():
            self.fallback = "MPS unavailable"
        if self.fallback:
            self.log.warning(f"{self.fallback}: {req} -> cpu")
            return "cpu"
        return req

    def _load_model(self) -> None:
        self.device = {"external": "remote", "predictions": "import"}.get(self.cfg.framework)
        if not self.device:
            self.device = self._resolve_device()
        args = self.cfg.framework, self.cfg.model_path, self.device
        if self.model is not None and self.cfg.framework == "external":
            self.device = getattr(self.model, "runtime_device", "simulation")
        elif self.cache is None or self.cfg.framework == "external":
            self.model = load_runner(*args)
        else:
            self.model, self.cache_hit = self.cache.get(*args)
        if getattr(self.model, "device", self.device) != self.device:
            self.fallback = getattr(self.model, "fallback", f"{self.cfg.framework}: CUDA unavailable in runner")
            self.log.warning(f"{self.fallback}: {self.device} -> cpu")
            self.device = self.model.device
        self.log.ok(f"Runner {self.cfg.framework} {self.cfg.model_path} {self.device} cache_hit={self.cache_hit}")

    def _model_names_as_dict(self) -> Optional[dict[int, str]]:
        names = getattr(self.model, "names", None)
        if not names: return None
        if isinstance(names, dict):
            return {int(k): str(v) for k, v in names.items()}
        if isinstance(names, (list, tuple)):
            return {i: str(n) for i, n in enumerate(names)}
        return None

    # ---------------- class resolution ----------------
    def _resolve_target_classes(self) -> None:
        """Xác định tập class sẽ prelabel + đánh giá.

        - Không khai báo --classes: toàn bộ class của model.names.
        - Có khai báo: ưu tiên tên trong model.names, sau đó --class-map,
          cuối cùng là id số. Class không tìm thấy → missing_in_model.
        """
        model_names = self._model_names_as_dict() or {}
        if not model_names:
            raise RuntimeError("Model không có .names — không xác định được class")

        name_lookup = {v.lower(): k for k, v in model_names.items()}
        id_set = set(model_names.keys())
        declared = self.cfg.classes
        missing: list[str] = []
        resolved_by_name: dict[str, int] = {}
        resolved_by_id: dict[int, str] = {}

        if not declared:
            target = id_set
            mode = "all"
            self.log.info(
                f"Không có --classes → prelabel toàn bộ {len(target)} class model")
        else:
            target: set[int] = set()
            for item in declared:
                item = item.strip()
                if not item:
                    continue
                key = item.lower()
                if key in name_lookup:
                    mid = name_lookup[key]
                    target.add(mid)
                    resolved_by_name[item] = mid
                    resolved_by_id[mid] = model_names[mid]
                elif self.cfg.class_map and item in self.cfg.class_map:
                    mid = self.cfg.class_map[item]
                    if mid in id_set:
                        target.add(mid)
                        resolved_by_name[item] = mid
                        resolved_by_id[mid] = item
                    else:
                        missing.append(item)
                        self.log.warning(
                            f"Class '{item}' từ --class-map trỏ tới id {mid} "
                            f"không có trong model")
                elif item.isdigit() and int(item) in id_set:
                    mid = int(item)
                    target.add(mid)
                    resolved_by_id[mid] = model_names[mid]
                    resolved_by_name[model_names[mid]] = mid
                else:
                    missing.append(item)
                    self.log.warning(f"Class '{item}' không có trong model")

            mode = "selected"
            if not target:
                raise RuntimeError(
                    f"Không có class nào hợp lệ từ --classes. "
                    f"Model classes: {list(model_names.values())}")
            if missing:
                self.log.warning(
                    f"{len(missing)} class khai báo không có trong model: {missing}")

        self._target_class_ids = target
        self.class_resolution = {
            "mode": mode,
            "model_classes": {int(k): v for k, v in model_names.items()},
            "declared_classes": list(declared or []),
            "resolved_by_name": resolved_by_name,
            "resolved_by_id": {int(k): v for k, v in resolved_by_id.items()},
            "target_class_ids": sorted(target),
            "target_class_names": [model_names[i] for i in sorted(target)],
            "missing_in_model": missing,
        }

        self.log.ok(
            f"Target classes ({len(target)}): "
            f"{[model_names[i] for i in sorted(target)]}")
        out = self.output_dir / "class_resolution.json"
        write_json(out, self.class_resolution)
        self.log.ok(f"Class resolution → {out}")

    # ---------------- GT ----------------
    def _load_or_convert_gt(self) -> None:
        if self.cfg.gt_path is None:
            self.log.warning("Không có --gt → mAP = null.")
            return
        if self.cfg.ann_format != "yolo":
            gt_yolo_dir = self.cfg.output_dir / "gt_yolo"
            self.log.info(f"Convert {self.cfg.ann_format} → YOLO: {gt_yolo_dir}")
            self._convert_stats = convert_to_yolo(
                self.cfg.gt_path, self.cfg.ann_format, self.image_root,
                gt_yolo_dir, categories=self.cfg.categories,
                geometry_filter=self.cfg.gt_geometry,
            )
            self.cfg.gt_path = gt_yolo_dir
            self.cfg.ann_format = "yolo"
            self.log.ok(f"Convert stats: {self._convert_stats}")

        self.gt_loader = YoloGtLoader(self.cfg.gt_path)
        gt_classes_txt = self.cfg.gt_path / "classes.txt"
        gt_names = read_classes_txt(gt_classes_txt)
        if not gt_names:
            raise ValueError(f"Missing GT class list: {gt_classes_txt}")
        model_names = self._model_names_as_dict() or {}
        self._gt_class_remap = resolve_gt_mapping(
            gt_names, model_names, self.cfg.classes, self.cfg.class_map)
        scope = set(self._gt_class_remap)
        self.model_to_gt = {mid: gid for gid, mid in self._gt_class_remap.items()}
        self._target_class_ids = scope
        self.output_names = dict(enumerate(gt_names))
        self.class_resolution.update(
            mode="selected" if self.cfg.classes else "all",
            model_classes=model_names, declared_classes=self.cfg.classes or [],
            resolved_by_name={gt_names[i]: mid for i, mid in self._gt_class_remap.items()},
            resolved_by_id={mid: gt_names[i] for mid, i in self.model_to_gt.items()},
            missing_in_model=[],
            excluded_gt=[name for i, name in enumerate(gt_names) if i not in scope],
            output_classes=self.output_names, model_to_gt=self.model_to_gt,
            target_class_ids=sorted(self._target_class_ids),
            target_class_names=[gt_names[i] for i in sorted(self._target_class_ids)],
        )
        write_json(self.output_dir / "class_resolution.json", self.class_resolution)
        (self.prelabel_dir / "classes.txt").write_text(
            "\n".join(gt_names) + "\n", encoding="utf-8")

    def _scan_gt_classes(self) -> None:
        """Quét tất cả file YOLO .txt để tìm class thực sự có GT.

        Giao với target để được valid_class_ids (dùng cho metric).
        """
        if self.gt_loader is None or not self._gt_class_remap:
            self._valid_class_ids = set()
            self.log.warning(
                "Không có GT mapping → không có class nào để đánh giá metric.")
            return

        seen: set[int] = set()
        for img_path in self.image_paths:
            gt_path = self.gt_loader.resolve(img_path, self.image_root)
            if gt_path is None:
                continue
            try:
                for line in gt_path.read_text(encoding="utf-8").splitlines():
                    parts = line.split()
                    if not parts:
                        continue
                    try:
                        gi = int(parts[0])
                    except ValueError:
                        continue
                    mid = self._gt_class_remap.get(gi)
                    if mid is not None and gi in self._target_class_ids:
                        seen.add(gi)
            except OSError:
                continue

        self._valid_class_ids = seen
        names = self.output_names or self._model_names_as_dict() or {}
        seen_names = [names.get(i, f"cls_{i}") for i in sorted(seen)]
        missing_gt = [names.get(i, f"cls_{i}")
                      for i in sorted(self._target_class_ids - seen)]
        self.log.ok(f"Valid classes (GT ∩ target): {seen_names} ({len(seen)})")
        if missing_gt:
            self.log.warning(
                f"Class prelabel nhưng không có GT → metric null: {missing_gt}")

    # ---------------- run ----------------
    def run(self, progress_cb: Optional[Callable[[int, int], None]] = None,
            cancel_event: Optional[threading.Event] = None) -> dict[str, Any]:
        self.counters = {"processed": 0, "failed": 0, "missing_gt": 0}
        self.missing_gt_count = 0
        self._cancelled = False
        preds_all: list[dict] = []
        preds_conf: list[dict] = []
        targets: list[dict] = []
        per_image: list[dict] = []
        latency_samples: list[dict] = []
        ignored_total = 0
        filtered_user_total = 0

        t0 = time.perf_counter()
        try:
            for idx, img_path in enumerate(self.image_paths, start=1):
                if cancel_event is not None and cancel_event.is_set():
                    self._cancelled = True
                    self.log.warning("Cancel event — dừng graceful.")
                    break
                try:
                    r = self._process_one(img_path)
                    self.counters["processed"] += 1
                    ignored_total += r["ignored"]
                    filtered_user_total += r["filtered_by_user"]

                    if self.counters["processed"] > WARMUP_IMAGES and self.cfg.framework not in ("predictions", "external"):
                        latency_samples.append(r["speed"])
                    if r["missing_gt_file"]:
                        self.counters["missing_gt"] += 1
                        self.missing_gt_count += 1
                    if r["missing_gt_file"] and (self.gt_loader is None or self.cfg.gt_skip_missing):
                        per_image.append({
                            "file": img_path.relative_to(self.image_root).as_posix(), "status": "missing_gt",
                            "num_gt": 0,
                            "num_pred": r["num_pred"],
                            "tp": 0, "misclassified": 0, "mislocalized": 0,
                            "fp": 0, "fn": 0, "correction_ops": 0,
                            "latency_ms": r["latency_ms"], "request_ms": r["request_ms"],
                        })
                        continue

                    preds_all.append(r["preds_all"])
                    preds_conf.append(r["preds_conf"])
                    targets.append(r["target"])

                    m = match_image(r["preds_conf"], r["target"],
                                    self.cfg.correction_iou)
                    ops = (len(m["misclassified"]) + len(m["mislocalized"])
                           + len(m["fp"]) + len(m["fn"]))
                    per_image.append({
                        "file": img_path.relative_to(self.image_root).as_posix(), "status": "ok",
                        "num_gt": len(r["target"]["boxes"]),
                        "num_pred": r["num_pred"],
                        "tp": len(m["tp"]),
                        "misclassified": len(m["misclassified"]),
                        "mislocalized": len(m["mislocalized"]),
                        "fp": len(m["fp"]), "fn": len(m["fn"]),
                        "correction_ops": ops,
                        "latency_ms": r["latency_ms"], "request_ms": r["request_ms"],
                    })

                except RunnerError:
                    raise
                except Exception as exc:
                    self.counters["failed"] += 1
                    self._record_error(img_path, exc)
                    per_image.append({
                        "file": img_path.relative_to(self.image_root).as_posix(), "status": "failed",
                        "error": repr(exc), "num_gt": 0, "num_pred": 0,
                        "tp": 0, "misclassified": 0, "mislocalized": 0,
                        "fp": 0, "fn": 0, "correction_ops": 0,
                        "latency_ms": None,
                    })
                finally:
                    if progress_cb is not None and len(per_image) == idx:
                        progress_cb(idx, self.total_images)
                if idx % max(1, self.total_images // 20) == 0 \
                        or idx == self.total_images:
                    self.log.progress(f"{idx}/{self.total_images}")
        except KeyboardInterrupt:
            self.log.warning("Ctrl+C — dừng graceful.")

        total_time = time.perf_counter() - t0
        summary = self._build_summary(
            preds_all, preds_conf, targets, per_image, latency_samples,
            ignored_total, filtered_user_total, total_time)
        self._write_reports(summary, per_image)
        self.log.ok(
            f"Summary: mAP={summary.get('mAP')} "
            f"mAP50={summary.get('mAP_50')} "
            f"corr.rate={summary.get('correction_rate')} "
            f"ignored={summary.get('ignored_predictions')} "
            f"filtered_by_user={summary.get('filtered_by_user')}")
        return summary

    # ---------------- per-image ----------------
    def _process_one(self, img_path: Path) -> dict:
        img = safe_imread(img_path)
        if img is None:
            raise ValueError(f"Không đọc được ảnh: {img_path}")

        if str(self.device).startswith("cuda"):
            torch.cuda.synchronize(self.device)
        t_pred = time.perf_counter()
        all_preds, speed = detect(self.model, img, self.cfg.eval_conf, self.cfg.iou_threshold,
                                  img_path.relative_to(self.image_root).as_posix())
        if str(self.device).startswith("cuda"):
            torch.cuda.synchronize(self.device)
        predict_ms = (time.perf_counter() - t_pred) * 1000.0

        if self.model_to_gt:
            ids = all_preds["labels"]
            all_preds["labels"] = ids.new_tensor(
                [self.model_to_gt.get(mid, -1) for mid in ids.tolist()])
        labels = all_preds["labels"]

        # Mask phân loại
        in_target = _class_mask(labels, self._target_class_ids)
        in_valid = _class_mask(labels, self._valid_class_ids)

        # Prelabel: (target + conf_threshold)
        preds_t = _slice(all_preds, in_target)
        conf_t = preds_t["scores"] >= self.cfg.conf_threshold
        preds_prelabel = _slice(preds_t, conf_t)

        # Metric: (valid + eval_conf) và (valid + conf_threshold)
        preds_met_all = _slice(all_preds, in_valid)
        conf_met = preds_met_all["scores"] >= self.cfg.conf_threshold
        preds_met_conf = _slice(preds_met_all, conf_met)

        # Đếm
        filtered_by_user = int((~in_target).sum())     # loại bởi --classes
        ignored = int((in_target & ~in_valid).sum())   # target nhưng không có GT

        # Lưu prelabel + preview (dùng preds_prelabel)
        self._save_prelabel(img_path, preds_prelabel, img.shape[:2])
        self._save_preview(img, preds_prelabel, img_path)

        target, missing = self._load_ground_truth(img_path, img.shape[:2])
        return {
            "preds_all": preds_met_all,
            "preds_conf": preds_met_conf,
            "target": target,
            "missing_gt_file": missing,
            "ignored": ignored,
            "filtered_by_user": filtered_by_user,
            "num_pred": len(preds_prelabel["boxes"]),
            "speed": {**(speed or {}), "predict_ms": predict_ms},
            "latency_ms": None if self.cfg.framework in ("predictions", "external") else round(predict_ms, 2),
            "request_ms": round(predict_ms, 2) if self.cfg.framework == "external" else None,
        }

    def _load_ground_truth(self, img_path: Path, shape: tuple[int, int]) -> tuple[dict, bool]:
        empty = {"boxes": torch.empty((0, 4)),
                 "labels": torch.empty(0, dtype=torch.long)}
        if self.gt_loader is None:
            return empty, True
        gt_path = self.gt_loader.resolve(img_path, self.image_root)
        if gt_path is None:
            return empty, True
        raw = self.gt_loader.load(gt_path, shape)
        if not self._gt_class_remap:
            return raw, False

        new_boxes, new_labels = [], []
        for box, lbl in zip(raw["boxes"], raw["labels"]):
            gi = int(lbl.item())
            if gi not in self.output_names:
                self.gt_loader.stats["unknown_class"] += 1
                continue
            if gi not in self._target_class_ids:
                continue     # GT class ngoài --classes → bỏ
            new_boxes.append(box)
            new_labels.append(gi)

        if not new_boxes:
            return empty, False
        return {"boxes": torch.stack(new_boxes),
                "labels": torch.tensor(new_labels, dtype=torch.long)}, False

    # ---------------- save ----------------
    def _save_prelabel(self, img_path: Path, preds: dict, shape: tuple[int, int]) -> None:
        rel = img_path.relative_to(self.image_root)
        out = self.prelabel_dir / rel.with_suffix(".txt")
        out.parent.mkdir(parents=True, exist_ok=True)
        H, W = shape
        lines = []
        for box, label in zip(preds["boxes"], preds["labels"]):
            x1, y1, x2, y2 = box.tolist()
            cx = ((x1 + x2) / 2) / W; cy = ((y1 + y2) / 2) / H
            bw = (x2 - x1) / W; bh = (y2 - y1) / H
            lines.append(f"{int(label)} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
        out.write_text("\n".join(lines), encoding="utf-8")

    def _save_preview(self, img: np.ndarray, preds: dict,
                      img_path: Path) -> None:
        vis = img.copy()
        cache: dict[str, tuple[int, int, int]] = {}
        for box, score, label in zip(
                preds["boxes"], preds["scores"], preds["labels"]):
            x1, y1, x2, y2 = box.tolist()
            name = self._class_name(int(label.item()))
            c = color_for(name, cache)
            draw_box(vis, x1, y1, x2, y2, c, f"{name} {float(score):.2f}")
        safe_imwrite(self.preview_dir / img_path.relative_to(self.image_root), vis)

    def _class_name(self, cid: int) -> str:
        names = self.output_names or getattr(self.model, "names", None)
        if isinstance(names, dict):
            return str(names.get(cid, f"cls_{cid}"))
        if isinstance(names, (list, tuple)) and 0 <= cid < len(names):
            return str(names[cid])
        return f"cls_{cid}"

    # ---------------- reports ----------------
    def _record_error(self, img_path: Path, exc: Exception) -> None:
        self.errors.append({"file": str(img_path), "error": repr(exc),
                            "traceback": traceback.format_exc()})
        self.log.error(f"{img_path.name} — {exc!r}")

    def _build_summary(self, preds_all, preds_conf, targets, per_image,
                   latency_samples, ignored_total, filtered_user_total,
                   total_time) -> dict:
        map_r = compute_map(preds_all, targets, self.output_names or self._model_names_as_dict(),
                        per_class_ap50_75=getattr(self.cfg, "per_class_ap50_75", True))
        matches = [match_image(p, t, self.cfg.correction_iou)
                for p, t in zip(preds_conf, targets)]
        agg = aggregate_matches(matches)

        num_gt = sum(len(t["boxes"]) for t in targets)
        num_pred = sum(len(p["boxes"]) for p in preds_conf)

        exported = sum(row["num_pred"] for row in per_image)
        dcount = detection_counts(agg, num_gt, num_pred)
        if not self.gt_loader:
            dcount["num_pred"] = exported
        per_image_ops = [d["correction_ops"] for d in per_image
                        if d["status"] == "ok"]
        num_images_ok = sum(1 for d in per_image if d["status"] == "ok")
        corr = correction_block(agg, num_gt, num_pred,
                                per_image_ops, num_images_ok)

        classes_names = self.output_names or self._model_names_as_dict() or {}
        mode = self.class_resolution.get("mode", "all")

        # --- Xác định tập class được export ---
        # mode=selected: giữ toàn bộ class user khai báo (dù num_gt=num_pred=0)
        # mode=all     : chỉ giữ class có GT thực tế (loại bỏ class 0/0)
        if mode == "selected":
            export_class_ids = sorted(self._target_class_ids)
        else:
            export_class_ids = sorted(self._valid_class_ids)

        # Confusion matrix compact — chỉ cho export_class_ids
        cm = confusion_matrix_block(matches, preds_conf, targets,
                                    export_class_ids)
        per_class = per_class_block(cm, classes_names,
                                    map_r.get("_raw_map_per_class"),
                                    map_r.get("_raw_classes"),
                                    map_r.get("AP50_per_class"),
                                    map_r.get("AP75_per_class"))

        # --- Filter AP_per_class theo export_class_ids ---
        export_set = set(export_class_ids)
        ap_filtered: dict[str, Any] = {}
        raw_classes = map_r.get("_raw_classes")
        raw_ap = map_r.get("_raw_map_per_class")
        if raw_classes is not None and raw_ap is not None:
            try:
                for cid_t, ap_t in zip(raw_classes.tolist(), raw_ap.tolist()):
                    cid_int = int(cid_t)
                    if cid_int not in export_set:
                        continue
                    ap_val = float(ap_t)
                    name = classes_names.get(cid_int, f"cls_{cid_int}")
                    ap_filtered[name] = None if ap_val < 0 else round(ap_val, 4)
            except Exception:
                ap_filtered = {}
        # Đảm bảo mọi class export đều có key (null nếu thiếu)
        for cid_int in export_class_ids:
            name = classes_names.get(cid_int, f"cls_{cid_int}")
            ap_filtered.setdefault(name, None)

        target_names_export = [classes_names.get(cid, f"cls_{cid}")
                            for cid in export_class_ids]
        cm_output = {
            "labels": target_names_export + ["background"],
            "matrix": cm["matrix"],
            "bg_index": cm["bg_index"],
        }

        ilvl = image_level_block(preds_conf, targets)
        sweep, best_conf = threshold_sweep_block(
            preds_conf, targets, matches, num_gt) if targets else ([], None)
        lat = latency_stats(latency_samples, WARMUP_IMAGES, self.cfg.eval_conf)
        requests = [{"predict_ms": row["request_ms"]} for row in per_image
                    if row.get("request_ms") is not None]
        env = environment_block()

        gt_stats = {k: self._convert_stats.get(k, 0)
                    + self.gt_loader.stats.get(k, 0)
                    for k in ("kept", "filtered_geometry",
                            "degenerate", "unknown_class")} \
            if self.gt_loader else None

        return {
            "model": self.cfg.model_path,
            "framework": self.cfg.framework,
            "runner": type(self.model).__name__,
            "requested_device": self.requested_device,
            "actual_device": self.device,
            "fallback": self.fallback,
            "cache_hit": self.cache_hit,
            "runner_load_ms": self.runner_load_ms,
            "total_images": self.total_images,
            "exported_predictions": exported,
            "processed_images": self.counters["processed"],
            "failed_images": self.counters["failed"],
            "evaluated_images": len(targets),
            "missing_gt_images": self.counters["missing_gt"],
            "mAP": map_r["mAP"], "mAP_50": map_r["mAP_50"],
            "mAP_75": map_r["mAP_75"],
            "mAP_primary_metric": "mAP@0.5:0.95",
            "mAP_iou_thresholds": [0.5, 0.55, 0.6, 0.65, 0.7,
                                0.75, 0.8, 0.85, 0.9, 0.95],
            "AP_per_class": ap_filtered,
            "latency_ms": lat["mean_ms"],
            **({"request_latency": latency_stats(requests, 0, self.cfg.eval_conf)} if requests else {}),
            "correction_rate": corr["rate"],
            "total_time_sec": round(total_time, 2),
            "gt_geometry": list(self.cfg.gt_geometry),
            "gt_stats": gt_stats,

            "device": self.device,
            "ignored_predictions": ignored_total,
            "filtered_by_user": filtered_user_total,
            "target_classes": target_names_export,
            "target_class_ids": export_class_ids,
            "missing_classes_in_model": self.class_resolution.get(
                "missing_in_model", []),
            "mAP_small": map_r["mAP_small"],
            "mAP_medium": map_r["mAP_medium"],
            "mAP_large": map_r["mAP_large"],
            "AR_1": map_r["AR_1"], "AR_10": map_r["AR_10"],
            "AR_100": map_r["AR_100"],
            "detection_counts": dcount,
            "correction": corr,
            "confusion_matrix": cm_output,
            "evaluated_classes": target_names_export,
            "evaluated_class_ids": export_class_ids,
            "cancelled": bool(self._cancelled),
            "per_class": per_class,
            "image_level": ilvl,
            "threshold_sweep": sweep,
            "best_f1_conf": best_conf,
            "latency": lat,
            "environment": env,
        }

    def _write_reports(self, summary: dict, per_image: list[dict]) -> None:
        out = self.cfg.output_dir
        write_json(out / "summary.json", summary)
        write_json(out / "report.json",
                   {"summary": summary, "per_image": per_image})
        write_json(out / "error_report.json", {"errors": self.errors})


def _has(mod: str) -> bool:
    try:
        __import__(mod); return True
    except ImportError:
        return False


def _slice(d: dict, mask: torch.Tensor) -> dict:
    return {"boxes": d["boxes"][mask], "scores": d["scores"][mask],
            "labels": d["labels"][mask]}


def _class_mask(labels: torch.Tensor, ids: set[int]) -> torch.Tensor:
    if len(labels) == 0:
        return torch.zeros(0, dtype=torch.bool)
    return torch.tensor([int(l) in ids for l in labels.tolist()],
                        dtype=torch.bool)
