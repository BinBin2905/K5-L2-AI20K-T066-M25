import json
import os

import pytest
import m25


def test_local_yolo_preserves_external_config(tmp_path, monkeypatch):
    model = tmp_path / "person.pt"
    model.touch()
    monkeypatch.setattr(m25.os, "environ", dict(os.environ, M25_YOLO_WEIGHTS=str(model),
        M25_DATA=str(tmp_path), M25_APPROVED_APIS="old=https://example.org",
        M25_API_TOKENS='{"https://example.org":"existing"}'))
    m25.configure_yolo()
    m25.configure_yolo()
    assert os.environ["M25_APPROVED_APIS"].split() == ["old=https://example.org", "yolo-person=" + m25.YOLO_URL]
    tokens = json.loads(os.environ["M25_API_TOKENS"])
    assert tokens["https://example.org"] == "existing"
    assert tokens[m25.YOLO_URL] == os.environ["M25_DEMO_TOKEN"]
    os.environ["M25_APPROVED_APIS"] = "yolo-person=https://example.org"
    with pytest.raises(SystemExit):
        m25.configure_yolo()
    (tmp_path / "models").mkdir()
    os.environ["M25_YOLO_WEIGHTS"] = str(model.rename(tmp_path / "models" / model.name))
    os.environ["M25_APPROVED_APIS"] = ""
    with pytest.raises(SystemExit):
        m25.configure_yolo()
