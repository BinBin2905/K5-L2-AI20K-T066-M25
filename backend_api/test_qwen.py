import json

import httpx
import pytest

from backend_api.core import ApiError
from backend_api.services import qwen


def summary(fp):
    return dict(evaluated_images=1, correction_rate=fp / 3,
                detection_counts=dict(num_gt=3, num_pred=3+fp, fp=fp, fn=0, mislocalized=0, misclassified=0),
                confusion_matrix=dict(labels=["private label", "background"], matrix=[[3, 0], [fp, 0]], bg_index=1))


def reply(content):
    return httpx.Response(200, request=httpx.Request("POST", "http://localhost"),
                          json={"model": "qwen3-1.7b", "choices": [
                              {"finish_reason": "stop", "message": {"content": json.dumps(content)}}]})


@pytest.mark.parametrize("compose,host", [("0", "127.0.0.1:18089"), ("1", "qwen:8080")])
def test_local_analysis(monkeypatch, compose, host):
    monkeypatch.setenv("M25_QWEN_COMPOSE", compose)
    def post(url, **kw):
        assert url == f"http://{host}/v1/chat/completions" and kw["trust_env"] is False
        assert "private label" not in str(kw)
        return reply({"gia_thuyet": "Có thể có các khung trùng.", "thu_nghiem": "Đếm số khung trên cùng một vật."})
    monkeypatch.setattr(httpx, "post", post)
    trial = dict(conf=.4, correction_rate=.33, precision=.8, recall=.7, num_pred=4)
    result = qwen.analyze(summary(1), dict(summary(2), threshold_sweep=[trial]))
    assert (result["focus"], result["before"], result["after"]) == ("Báo dư", 1, 2)
    assert result["trial"]["conf"] == .4


@pytest.mark.parametrize("content", [{}, {"gia_thuyet": "Có thể dư 99 khung.", "thu_nghiem": "Xem các ảnh lỗi."},
                                    {"gia_thuyet": "Có thể có các khung trùng.", "thu_nghiem": "Tăng ngưỡng confidence."}])
def test_unverified_text_rejected(monkeypatch, content):
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: reply(content))
    with pytest.raises(ApiError) as err:
        qwen.analyze(summary(1), summary(2))
    assert err.value.status == 502


def test_incompatible_busy_offline(monkeypatch):
    with pytest.raises(ApiError) as err:
        qwen.analyze(summary(1), dict(summary(2), failed_images=1))
    assert err.value.status == 409
    with qwen._lock, pytest.raises(ApiError) as err:
        qwen.analyze(summary(1), summary(2))
    assert err.value.status == 429

    def offline(*args, **kwargs):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(httpx, "post", offline)
    with pytest.raises(ApiError) as err:
        qwen.analyze(summary(1), summary(2))
    assert err.value.status == 503 and not qwen._lock.locked()
