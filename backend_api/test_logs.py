import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from backend_api.core import ApiError
from backend_api.logging_conf import RequestLoggingMiddleware
from backend_api.routers import logs
from backend_api.routers.health import router as health_router


def app_for_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(logs.settings, "workspace", tmp_path)
    app = FastAPI()
    @app.exception_handler(ApiError)
    async def handle_api_error(_request, exc):
        return JSONResponse(status_code=exc.status, content=exc.payload)

    app.include_router(logs.router)
    return app


def test_log_file_filters_and_multiline_messages(tmp_path, monkeypatch):
    app = app_for_logs(tmp_path, monkeypatch)
    (tmp_path / "api.log").write_text(
        "2026-12-11 09:00:00 | INFO    | backend_api.routers.jobs | GET /jobs → 200\n"
        "2026-12-11 09:00:01 | ERROR   | backend_api.services.upload_service | Convert failed\n"
        "Traceback details: Nhãn sai | detail\n",
        encoding="utf8",
    )
    (tmp_path / "api.log.1").write_text(
        "2026-12-10 17:00:00 | INFO    | prelabel_api | old record\n", encoding="utf8",
    )
    (tmp_path / "other.log").write_text("private", encoding="utf8")

    with TestClient(app, client=("127.0.0.1", 50001)) as client:
        assert [row["name"] for row in client.get("/logs/files").json()] == ["api.log", "api.log.1"]
        assert client.get("/logs", params={"file": "other.log"}).status_code == 404
        assert client.get("/logs", params={"file": "api.log.1"}).json()["entries"][0]["source"] == "prelabel_api"
        response = client.get("/logs", params={
            "level": "ERROR", "source": "backend_api.services.upload_service", "q": "NHÃN SAI",
        }).json()
        assert response["total"] == 1
        assert response["entries"][0]["message"] == "Convert failed\nTraceback details: Nhãn sai | detail"
        assert "backend_api.routers.jobs" in response["sources"]
        assert client.get("/logs", params={"limit": 1, "offset": 1}).json()["entries"][0]["level"] == "INFO"

    with TestClient(app, client=("192.0.2.10", 50001)) as client:
        assert client.get("/logs/files").status_code == 403
        assert client.get("/logs").status_code == 403


def test_request_logging_uses_router_module(monkeypatch):
    app = FastAPI()
    app.include_router(health_router)
    app.add_middleware(RequestLoggingMiddleware)
    records = []
    logger = logging.getLogger("backend_api.routers.health")
    monkeypatch.setattr(logger, "log", lambda level, *args: records.append((level, args)))
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
    assert records[0][0] == logging.INFO
    assert "/health" in records[0][1]


def test_compose_logs_only_accept_configured_gateway(tmp_path, monkeypatch):
    app = app_for_logs(tmp_path, monkeypatch)
    monkeypatch.setattr(logs, "BRIDGE", logs.ip_address("172.19.0.1"))
    monkeypatch.setattr(logs.socket, "gethostbyname", lambda name: "172.19.0.3")
    with TestClient(app, client=("172.19.0.1", 50001)) as client:
        assert client.get("/logs/files").status_code == 200
    with TestClient(app, client=("172.19.0.2", 50001)) as client:
        assert client.get("/logs/files", headers={"X-Forwarded-For": "127.0.0.1"}).status_code == 403
    with TestClient(app, client=("172.19.0.3", 50001)) as client:
        assert client.get("/logs/files", headers={"X-Forwarded-For": "172.19.0.1"}).status_code == 200
        assert client.get("/logs", headers={"X-Forwarded-For": "127.0.0.1, 172.19.0.2"}).status_code == 403
        assert client.get("/logs/files").status_code == 403
