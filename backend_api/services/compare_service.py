# CompareService: fairness trên config job, delta so với job đầu, warning không chặn.
from __future__ import annotations

from typing import Any, Optional

from backend_api.core import ApiError, check_id, finite_or_none, warning
from backend_api.services.job_service import FAIRNESS_KEYS, JobService
from backend_api.services.series_service import SeriesService

_DELTA_KEYS = (
    "mAP",
    "mAP_50",
    "mAP_75",
    "precision",
    "recall",
    "f1",
    "latency_ms",
    "fps",
    "correction_rate",
)

_METRIC_META = {
    "mAP": "higher_better", "mAP_50": "higher_better", "mAP_75": "higher_better",
    "mAP_small": "higher_better", "mAP_medium": "higher_better",
    "mAP_large": "higher_better", "AR_100": "higher_better",
    "precision": "higher_better", "recall": "higher_better", "f1": "higher_better",
    "correction_rate": "lower_better",
    "latency_mean_ms": "lower_better", "latency_median_ms": "lower_better",
    "latency_p95_ms": "lower_better", "fps": "higher_better",
}

FAIRNESS_KEYS = ("images_upload_id", "images_hash", "gt_upload_id", "gt_hash",
                 "classes", "skip_missing_gt", "conf_threshold", "eval_conf",
                 "iou_threshold", "correction_iou")

class CompareService:
    def __init__(self, jobs: JobService, series: SeriesService) -> None:
        self.jobs = jobs
        self.series = series

    # def compare(self, job_ids: list[str]) -> dict:
    #     if len(job_ids) < 2:
    #         raise ApiError(400, "invalid_request", "Cần ít nhất 2 job_ids")
    #     rows = []
    #     reference = None
    #     for job_id in job_ids:
    #         check_id(job_id, "job_id")
    #         job = self.jobs.get(job_id)
    #         if job["status"] != "done":
    #             raise ApiError(409, "conflict", f"Job {job_id} status={job['status']}, chưa done")
    #         snap = self.jobs.fairness_view(job)
    #         if reference is None:
    #             reference = snap
    #         else:
    #             diffs = [key for key in FAIRNESS_KEYS if not _same(key, snap.get(key), reference.get(key))]
    #             if diffs:
    #                 raise ApiError(
    #                     409,
    #                     "unfair_compare",
    #                     f"Job {job_id} khác các trường {diffs} so với job đầu",
    #                 )
    #         summary = self.jobs.result(job_id)["summary"]
    #         rows.append((job, summary))
    #     return _build(rows)

    def compare(self, job_ids=None, group_id=None, series_id=None,
                baseline=None, rounds=None) -> dict:
        mode = sum(1 for x in (job_ids, group_id, series_id) if x)
        if mode != 1:
            raise ApiError(400, "invalid_request",
                           "Cần đúng một trong job_ids/group_id/series_id")
        base = baseline or ("previous" if series_id else "first")
        if series_id:
            return self._series(series_id, rounds, base)
        if group_id:
            ids = self.jobs.group_job_ids(group_id)
            if not ids:
                raise ApiError(404, "not_found", f"group_id {group_id} không có job")
        else:
            ids = job_ids
        return self._by_ids(ids, base)


 # ---------------- job_ids / group_id ----------------
    def _by_ids(self, job_ids, baseline):
        if len(job_ids) < 2:
            raise ApiError(400, "invalid_request", "Cần ít nhất 2 job")
        rows = []
        reference = None
        for jid in job_ids:
            check_id(jid, "job_id")
            job = self.jobs.get(jid)
            if job["status"] != "done":
                raise ApiError(409, "job_not_done",
                               f"Job {jid} status={job['status']}, chưa done")
            snap = self.jobs.fairness_view(job)
            if reference is None:
                reference = snap
            else:
                diffs = [{"field": k,
                          "values": {jid: snap.get(k), job_ids[0]: reference.get(k)}}
                         for k in FAIRNESS_KEYS
                         if not _same(k, snap.get(k), reference.get(k))]
                if diffs:
                    raise ApiError(409, "unfair_compare",
                                   f"Job {jid} khác job đầu", diff=diffs)
            rows.append((job, self.jobs.result(jid)["summary"]))

        items = [self._job_metrics(job, summary) for job, summary in rows]
        warnings = self._collect_warnings(items)
        delta = self._delta(items, baseline)
        for item in items:
            item["delta"] = delta.get(item["job_id"])
        return {"jobs": items, "delta": delta,
                "warnings": warnings, "metric_meta": _METRIC_META}

    def _job_metrics(self, job, summary) -> dict:
        per_class_src = summary.get("per_class") if isinstance(summary.get("per_class"), dict) else {}
        latency = summary.get("latency") if isinstance(summary.get("latency"), dict) else {}
        counts = summary.get("detection_counts") if isinstance(summary.get("detection_counts"), dict) else {}
        corr = summary.get("correction") if isinstance(summary.get("correction"), dict) else {}
        ops = corr.get("ops") if isinstance(corr.get("ops"), dict) else {}
        per_class = {}
        for name, entry in per_class_src.items():
            if not isinstance(entry, dict):
                per_class[name] = None
                continue
            per_class[name] = {k: finite_or_none(entry.get(k))
                               for k in ("num_gt","num_pred","tp","fp","fn",
                                        "precision","recall","f1","AP","AP50","AP75")}
        return {
            "job_id": job["job_id"],
            "slot": job.get("slot"),
            "round": job.get("round"),
            "label": job.get("label"),
            "model": job["model"],
            "model_meta": {
                "name": job["model"],
                "display_name": (job.get("model_meta") or {}).get("display_name"),
                "type": (job.get("model_meta") or {}).get("type"),
                "sha256": (job.get("model_meta") or {}).get("sha256"),
            },
            "summary": summary,
            "warnings": job.get("warnings") or [],
            "device": summary.get("device"),
            "evaluated_images": summary.get("evaluated_images"),
            "failed_images": summary.get("failed_images"),
            "missing_gt_images": summary.get("missing_gt_images"),
            "evaluated_classes": summary.get("evaluated_classes")
                or summary.get("target_classes") or [],
            "mAP": finite_or_none(summary.get("mAP")),
            "mAP_50": finite_or_none(summary.get("mAP_50")),
            "mAP_75": finite_or_none(summary.get("mAP_75")),
            "mAP_small": finite_or_none(summary.get("mAP_small")),
            "mAP_medium": finite_or_none(summary.get("mAP_medium")),
            "mAP_large": finite_or_none(summary.get("mAP_large")),
            "AR_100": finite_or_none(summary.get("AR_100")),
            "precision": finite_or_none(counts.get("precision")),
            "recall": finite_or_none(counts.get("recall")),
            "f1": finite_or_none(counts.get("f1")),
            "correction_rate": finite_or_none(summary.get("correction_rate")),
            "correction_ops": {"class_fix": ops.get("class_fix"),
                               "box_fix": ops.get("box_fix"),
                               "delete": ops.get("delete"), "add": ops.get("add")},
            "images_needing_correction": corr.get("images_needing_correction"),
            "latency": {"mean_ms": finite_or_none(latency.get("mean_ms")),
                        "median_ms": finite_or_none(latency.get("median_ms")),
                        "p95_ms": finite_or_none(latency.get("p95_ms")),
                        "fps": finite_or_none(latency.get("fps"))},
            "best_f1_conf": finite_or_none(summary.get("best_f1_conf")),
            "per_class": per_class,
        }

    def _delta(self, items, baseline):
        if len(items) < 2:
            return {}
        deltas = {}
        base = items[0]
        for idx in range(1, len(items)):
            ref = base if baseline == "first" else items[idx - 1]
            deltas[items[idx]["job_id"]] = {
                k: (None if ref.get(k) is None or items[idx].get(k) is None
                    else finite_or_none(items[idx][k] - ref[k]))
                for k in _DELTA_KEYS
            }
        return deltas

    def _collect_warnings(self, items) -> list[dict]:
        warnings = []
        devices = {it.get("device") for it in items}
        if len(devices - {None}) > 1:
            warnings.append(warning("device_mismatch",
                                    "summary.device khác nhau giữa các job"))
        evals = {it.get("evaluated_images") for it in items}
        if len(evals - {None}) > 1:
            warnings.append(warning("evaluated_images_mismatch",
                                    "evaluated_images khác nhau giữa các job"))
        # class set mismatch
        keysets = {it["job_id"]: frozenset(str(c).lower() for c in it.get("evaluated_classes") or [])
                   for it in items}
        common = set.intersection(*(set(keys) for keys in keysets.values())) if keysets else set()
        if any(ks != set(keysets[items[0]["job_id"]]) for ks in keysets.values()):
            only_in = {jid: sorted(ks - common) for jid, ks in keysets.items() if ks - common}
            warnings.append(warning(
                "class_set_mismatch",
                "Tập class đánh giá khác nhau; so sánh trên giao (common) là công bằng.",
            ) | {"common_classes": sorted(common), "only_in": only_in})
            # common_summary
            for it in items:
                it["common_summary"] = self._common_summary(it, common)
        return warnings

    def _common_summary(self, it, common: set[str]) -> dict:
        per = it.get("per_class") or {}
        names = [n for n in per if n.lower() in common]
        aps = [per[n].get("AP") for n in names if per.get(n) and per[n].get("AP") is not None]
        mean_ap = (sum(aps) / len(aps)) if aps else None
        tp = sum(int(per[n].get("tp") or 0) for n in names)
        fp = sum(int(per[n].get("fp") or 0) for n in names)
        fn = sum(int(per[n].get("fn") or 0) for n in names)
        precision = tp / (tp + fp) if (tp + fp) else None
        recall = tp / (tp + fn) if (tp + fn) else None
        f1 = 2 * precision * recall / (precision + recall) \
            if (precision and recall) else None
        return {"mean_AP": finite_or_none(mean_ap),
                "precision": finite_or_none(precision),
                "recall": finite_or_none(recall),
                "f1": finite_or_none(f1)}

    # ---------------- series ----------------
    def _series(self, series_id: str, rounds_filter, baseline: str) -> dict:
        s = self.series.get(series_id) if self.series else None
        if s is None:
            raise ApiError(404, "not_found", f"Series {series_id} không tồn tại")
        out_rounds = []
        by_slot_history: dict[str, list[dict]] = {}
        for r in s["rounds"]:
            jobs = [self.jobs.load(jid) for jid in r.get("job_ids") or []
                    if self.jobs.load(jid)]
            slots = {}
            for j in jobs:
                slot = j.get("slot") or "A"
                if j["status"] == "done":
                    sm = self.jobs.result(j["job_id"])["summary"]
                    slots[slot] = self._job_metrics(j, sm)
                    slots[slot]["job_status"] = "done"
                    by_slot_history.setdefault(slot, []).append(slots[slot])
                else:
                    slots[slot] = {"job_id": j["job_id"], "slot": slot,
                                   "round": r["round"], "label": r.get("label"),
                                   "job_status": j["status"],
                                   "model": {"name": j["model"]}}
            statuses = [j["status"] for j in jobs]
            if not statuses:
                round_status = "queued"
            elif any(x in ("queued", "running") for x in statuses):
                round_status = "running"
            elif all(x == "done" for x in statuses):
                round_status = "done"
            elif any(x == "cancelled" for x in statuses):
                round_status = "cancelled"
            else:
                round_status = statuses[0]
            ab = None
            if (round_status == "done" and "A" in slots and "B" in slots
                    and slots["A"].get("job_status") == "done"
                    and slots["B"].get("job_status") == "done"):
                ab = self._delta([slots["A"], slots["B"]], "first")
            vs = self._vs_previous(s, r["round"], slots, by_slot_history, baseline)
            if rounds_filter and r["round"] not in rounds_filter:
                continue
            out_rounds.append({
                "round": r["round"], "group_id": r["group_id"],
                "label": r.get("label"), "note": r.get("note"),
                "status": round_status, "slots": slots,
                "ab_compare": ab, "vs_baseline": vs,
            })
        return {
            "series": self.series.public(s, with_rounds=False),
            "baseline": baseline,
            "rounds": out_rounds,
            "trend": self._trend(by_slot_history),
            "warnings": [],
            "metric_meta": _METRIC_META,
        }

    def _vs_previous(self, s, current_round, current_slots, history, baseline) -> dict:
        out = {}
        for slot, cur in current_slots.items():
            if cur.get("job_status") != "done":
                continue
            prev = None
            candidates = history.get(slot, [])
            if baseline == "previous":
                candidates = reversed(candidates)
            for it in candidates:
                if it is not cur and (it.get("round") or 0) < current_round:
                    prev = it
                    break
            if prev is None:
                continue
            out[slot] = {k: (None if prev.get(k) is None or cur.get(k) is None
                             else finite_or_none(cur[k] - prev[k]))
                         for k in _DELTA_KEYS}
        return out

    def _trend(self, history) -> dict:
        trend = {}
        keys = ("mAP", "f1", "correction_rate", "latency")
        for slot, items in history.items():
            ordered = sorted(items, key=lambda x: x.get("round") or 0)
            trend[slot] = {
                "mAP": [x.get("mAP") for x in ordered],
                "f1": [x.get("f1") for x in ordered],
                "correction_rate": [x.get("correction_rate") for x in ordered],
                "latency_mean_ms": [(x.get("latency") or {}).get("mean_ms")
                                    for x in ordered],
            }
        return trend

    # ---------------- CSV (D4) ----------------
    def to_csv(self, result: dict, series_id: Optional[str]) -> str:
        import csv, io
        buf = io.StringIO()
        cols = ["round", "label", "slot", "model", "sha256", "mAP", "mAP_50",
                "mAP_75", "mAP_small", "mAP_medium", "mAP_large", "AR_100",
                "precision", "recall", "f1", "correction_rate",
                "latency_mean_ms", "latency_median_ms", "latency_p95_ms", "fps",
                "evaluated_images", "failed_images"]
        writer = csv.DictWriter(buf, fieldnames=cols)
        writer.writeheader()
        rows = []
        if "rounds" in result:
            for r in result["rounds"]:
                for slot, metrics in r["slots"].items():
                    if metrics.get("job_status") != "done":
                        continue
                    rows.append(self._csv_row(r["round"], r.get("label"),
                                              slot, metrics))
        else:
            for it in result["jobs"]:
                rows.append(self._csv_row(it.get("round"), it.get("label"),
                                          it.get("slot"), it))
        for row in rows:
            writer.writerow(row)
        return buf.getvalue()

    @staticmethod
    def _csv_row(round_no, label, slot, m) -> dict:
        lat = m.get("latency") or {}
        model = m.get("model_meta") or m.get("model") or {}
        if isinstance(model, str):
            model = {"name": model}
        return {
            "round": round_no, "label": label, "slot": slot,
            "model": model.get("name"),
            "sha256": model.get("sha256"),
            "mAP": m.get("mAP"), "mAP_50": m.get("mAP_50"),
            "mAP_75": m.get("mAP_75"), "mAP_small": m.get("mAP_small"),
            "mAP_medium": m.get("mAP_medium"), "mAP_large": m.get("mAP_large"),
            "AR_100": m.get("AR_100"),
            "precision": m.get("precision"), "recall": m.get("recall"),
            "f1": m.get("f1"), "correction_rate": m.get("correction_rate"),
            "latency_mean_ms": lat.get("mean_ms"),
            "latency_median_ms": lat.get("median_ms"),
            "latency_p95_ms": lat.get("p95_ms"),
            "fps": lat.get("fps"),
            "evaluated_images": m.get("evaluated_images"),
            "failed_images": m.get("failed_images"),
        }
    
    def _series_compare(self, sid, rounds):
        s = self.series.get(sid)
        out_rounds = []
        for r in s["rounds"]:
            if rounds and r["round"] not in rounds:
                continue
            slots = {}
            for jid in r.get("job_ids") or []:
                j = self.jobs._jobs.get(jid)
                if not j: continue
                metrics = self._job_metrics(j) if j["status"] == "done" else None
                if metrics is not None:
                    metrics["job_status"] = j["status"]
                    slots[j.get("slot") or "A"] = metrics
                else:
                    slots[j.get("slot") or "A"] = {"job_id": jid,
                                                "job_status": j["status"],
                                                "slot": j.get("slot")}
            statuses = [self.jobs._jobs[jid]["status"] for jid in r.get("job_ids") or []
                        if jid in self.jobs._jobs]
            round_status = "running" if any(s in ("queued", "running") for s in statuses) else \
                        ("done" if all(s == "done" for s in statuses) else statuses[0])
            out_rounds.append({"round": r["round"], "group_id": r["group_id"],
                            "label": r.get("label"), "note": r.get("note"),
                            "status": round_status, "slots": slots,
                            "ab_compare": None, "vs_previous": None})
        return {"series": self.series.public(s, with_rounds=False),
                "rounds": out_rounds, "trend": self._trend(out_rounds),
                "warnings": [], "metric_meta": _METRIC_META}

def _same(key: str, left: Any, right: Any) -> bool:
    if key == "classes":
        return _class_key(left) == _class_key(right)
    if key == "class_map":
        return left == right
    return left == right


def _class_key(value: Any) -> frozenset:
    if not value:
        return frozenset()
    return frozenset(str(item).strip().lower() for item in value)


def _num(summary: dict, key: str) -> Optional[float]:
    value = summary.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _build(rows: list[tuple[dict, dict]]) -> dict:
    names: set[str] = set()
    devices: list[Any] = []
    for _, summary in rows:
        per_class = summary.get("per_class") if isinstance(summary.get("per_class"), dict) else {}
        names.update(str(key) for key in per_class)
        devices.append(summary.get("device"))
    ordered = sorted(names)
    items = []
    for job, summary in rows:
        per_class = summary.get("per_class") if isinstance(summary.get("per_class"), dict) else {}
        latency = summary.get("latency") if isinstance(summary.get("latency"), dict) else {}
        counts = summary.get("detection_counts") if isinstance(summary.get("detection_counts"), dict) else {}
        correction = summary.get("correction") if isinstance(summary.get("correction"), dict) else {}
        ops = correction.get("ops") if isinstance(correction.get("ops"), dict) else {}
        items.append(
            {
                "job_id": job["job_id"],
                "model": job["model"],
                "mAP": _num(summary, "mAP"),
                "mAP_50": _num(summary, "mAP_50"),
                "mAP_75": _num(summary, "mAP_75"),
                "mAP_small": _num(summary, "mAP_small"),
                "mAP_medium": _num(summary, "mAP_medium"),
                "mAP_large": _num(summary, "mAP_large"),
                "precision": _num(counts, "precision"),
                "recall": _num(counts, "recall"),
                "f1": _num(counts, "f1"),
                "latency_ms": _num(summary, "latency_ms"),
                "latency_median_ms": _num(latency, "median_ms"),
                "latency_p95_ms": _num(latency, "p95_ms"),
                "fps": _num(latency, "fps"),
                "correction_rate": _num(summary, "correction_rate"),
                "correction_ops": {
                    "class_fix": ops.get("class_fix"),
                    "box_fix": ops.get("box_fix"),
                    "delete": ops.get("delete"),
                    "add": ops.get("add"),
                },
                "total_time_sec": _num(summary, "total_time_sec"),
                "target_classes": summary.get("target_classes")
                if isinstance(summary.get("target_classes"), list)
                else None,
                "per_class": {name: per_class.get(name) for name in ordered},
                "_class_keys": set(per_class),
            }
        )
    base = items[0]
    delta = {}
    for item in items[1:]:
        delta[item["job_id"]] = {
            key: finite_or_none(None if base[key] is None or item[key] is None else item[key] - base[key])
            for key in _DELTA_KEYS
        }
    warnings = []
    if len({device for device in devices}) > 1:
        warnings.append(warning("device_mismatch", "summary.device khác nhau giữa các job"))
    base_keys = items[0]["_class_keys"]
    mismatched = []
    for item in items[1:]:
        if item["_class_keys"] != base_keys:
            only_base = sorted(base_keys - item["_class_keys"])
            only_item = sorted(item["_class_keys"] - base_keys)
            mismatched.append(f"{item['job_id']}: thiếu {only_base}, thừa {only_item}")
    if mismatched:
        warnings.append(
            warning("class_set_mismatch", "Tập per_class khác job đầu: " + "; ".join(mismatched))
        )
    for item in items:
        item.pop("_class_keys", None)
    return {"jobs": items, "delta": delta, "warnings": warnings}
