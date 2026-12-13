"""Opt-in CPU analysis of a verified job pair. No files or user text in the prompt."""
import json
import os
import threading

import httpx

from backend_api.core import ApiError

_lock = threading.Lock()
_errors = {
    "fp": "Báo dư", "fn": "Bỏ sót",
    "misclassified": "Nhầm lớp", "mislocalized": "Lệch khung",
}
_checks = {
    "fp": ["Có thể có các khung trùng.", "Có thể model nhận nhầm vùng nền thành vật thể."],
    "fn": ["Có thể model bỏ sót vật nhỏ.", "Có thể vật bị che khuất một phần."],
    "misclassified": ["Có thể hai lớp dễ bị nhầm về hình dáng.", "Có thể ánh xạ ID lớp chưa khớp với GT."],
    "mislocalized": ["Có thể tọa độ bị lệch sau khi đổi kích thước ảnh.", "Có thể nhãn GT chưa sát vật thể."],
}
_prompt = """Phân tích lỗi của detector. Viết JSON tiếng Việt.
gia_thuyet: chọn một giả thuyết được cung cấp cho nhóm lỗi ưu tiên.
thu_nghiem: một câu tối đa 20 từ hướng dẫn người duyệt cách kiểm chứng giả thuyết đã chọn trên ảnh và nhãn GT.
Viết ngắn, không ghi con số, không kết luận nguyên nhân, không chỉnh tham số.
/no_think"""


def evidence(base, candidate):
    a, b = base.get("detection_counts"), candidate.get("detection_counts")
    if (not a or not b or not a.get("num_gt") or a["num_gt"] != b.get("num_gt")
            or base.get("failed_images") or candidate.get("failed_images")
            or not base.get("evaluated_images") or base["evaluated_images"] != candidate.get("evaluated_images")):
        raise ApiError(409, "analysis_data", "Cần cùng số ảnh đánh giá, có GT và không có ảnh lỗi.")
    supports = []
    for s in (base, candidate):
        cm = s.get("confusion_matrix") or {}
        labels, rows = cm.get("labels", []), cm.get("matrix", [])
        if (len(labels) < 2 or len(set(labels)) != len(labels) or len(rows) != len(labels)
                or cm.get("bg_index") not in range(len(labels))
                or any(len(row) != len(labels) for row in rows)):
            raise ApiError(409, "analysis_matrix", "Thiếu ma trận tương thích.")
        supports.append({name: sum(rows[i]) for i, name in enumerate(labels) if i != cm["bg_index"]})
    if supports[0] != supports[1]:
        raise ApiError(409, "analysis_classes", "Số GT theo lớp khác nhau.")
    if any(type(c.get(k)) is not int or c[k] < 0 for c in (a, b) for k in _errors):
        raise ApiError(409, "analysis_counts", "Thiếu số liệu lỗi.")
    # Prefer regressions. If none, review the largest remaining source of manual work.
    growing = [k for k in _errors if b[k] > a[k]]
    key = max(growing, key=lambda k: b[k] - a[k]) if growing else max(_errors, key=b.get)
    if not b[key]:
        raise ApiError(409, "analysis_clean", "Không còn lỗi cần phân tích ở ngưỡng này.")
    # The sweep only filters existing predictions. It cannot recover discarded boxes.
    trial = None
    rate = candidate.get("correction_rate")
    if key == "fp" and rate is not None:
        points = [p for p in candidate.get("threshold_sweep") or []
                  if p.get("correction_rate") is not None and p["correction_rate"] < rate
                  and p.get("recall") is not None and p.get("precision") is not None
                  and p["num_pred"] < b["num_pred"]]
        if points:
            point = min(points, key=lambda p: p["correction_rate"])
            trial = {k: point[k] for k in ("conf", "precision", "recall", "correction_rate")}
    return key, {"trial": trial, "focus": _errors[key], "before": a[key], "after": b[key],
            "basis": "tăng nhiều nhất" if growing else "còn nhiều nhất"}


def analyze(base, candidate):
    key, facts = evidence(base, candidate)
    if not _lock.acquire(blocking=False):
        raise ApiError(429, "analysis_busy", "AI đang phân tích một cặp khác. Hãy thử lại sau.")
    host = "qwen:8080" if os.getenv("M25_QWEN_COMPOSE") == "1" else "127.0.0.1:18089"
    try:
        prompt = (f"Chỉ kiểm tra lỗi {facts['focus']} ({facts['basis']}). "
                  f"Mốc: {facts['before']}, model mới: {facts['after']}. "
                  "Chọn một giả thuyết, chỉ mô tả phép kiểm tra cho giả thuyết này: " + " ".join(_checks[key]))
        schema = {"type": "object", "properties": {
                      "gia_thuyet": {"type": "string", "enum": _checks[key]}, "thu_nghiem": {"type": "string"}},
                  "required": ["gia_thuyet", "thu_nghiem"], "additionalProperties": False}
        response = httpx.post(f"http://{host}/v1/chat/completions", trust_env=False,
            timeout=httpx.Timeout(90, connect=2), json={
                "model": "qwen3-1.7b", "temperature": 0, "max_tokens": 240,
                "messages": [{"role": "system", "content": _prompt}, {"role": "user", "content": prompt}],
                "response_format": {"type": "json_schema", "json_schema": {"name": "review", "schema": schema}},
            })
        packet = response.raise_for_status().json()
        choice = packet["choices"][0]
        text = json.loads(choice["message"]["content"])
        if (packet["model"] != "qwen3-1.7b" or choice["finish_reason"] != "stop" or not isinstance(text, dict)
                or set(text) != set(schema["required"])
                or any(not isinstance(v, str) or not 10 <= len(v.strip()) <= 500
                       or any(c.isdigit() for c in v) for v in text.values())
                or any(word in v.casefold() for word in ("ngưỡng", "confidence", "threshold", "mức tin cậy", "tham số")
                       for v in text.values())):
            raise ValueError("invalid analysis")
        if text["gia_thuyet"] not in _checks[key]:
            raise ValueError("unsupported conclusion")
        return {**facts, **text}
    except httpx.HTTPError as exc:
        raise ApiError(503, "analysis_offline", f"AI chưa sẵn sàng. Kiểm tra llama-server tại {host}.") from exc
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ApiError(502, "analysis_invalid", "Bỏ qua phản hồi AI không hợp lệ. Dùng bảng thống kê bên trên.") from exc
    finally:
        _lock.release()
