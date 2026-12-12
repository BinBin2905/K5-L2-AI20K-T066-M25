"""Connect tests to the worker's actual HTTP routes without using a user's server."""
import pytest


@pytest.fixture(autouse=True)
def isolated_sandbox(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from backend_api.services.sandbox_client import sandbox
    import worker_api

    monkeypatch.setattr(worker_api, "root", tmp_path)
    monkeypatch.setattr(worker_api, "active", None)
    monkeypatch.setattr(worker_api, "cache", worker_api.RunnerCache())
    with TestClient(worker_api.app, headers={"X-M25-Client": "backend"}) as client:
        monkeypatch.setattr(sandbox, "http", client)
        yield
