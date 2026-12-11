import asyncio
from unittest.mock import patch

import pytest

from backend_api.events import EventStore, UploadEventsMiddleware


@pytest.mark.parametrize("outcome", ["done", "cancelled", "failed"])
def test_upload_event_lifecycle_uses_same_id(outcome):
    store = EventStore()
    cursor, _ = store.snapshot(None)
    key = "a" * 32
    payload = [
        {"type": "http.request", "body": b"12345", "more_body": True},
        {"type": "http.disconnect"} if outcome == "cancelled"
        else {"type": "http.request", "body": b"67890", "more_body": False},
    ]

    async def receive():
        return payload.pop(0)

    async def send(_message):
        pass

    async def app(_scope, receive, send):
        await receive()
        await receive()
        await send({"type": "http.response.start", "status": 200 if outcome == "done" else 400})

    with patch("backend_api.events.events", store):
        asyncio.run(UploadEventsMiddleware(app)({
            "type": "http", "path": "/uploads", "method": "POST",
            "headers": [(b"content-type", b"multipart/form-data"), (b"content-length", b"10"),
                        (b"x-event-id", key.encode())],
        }, receive, send))

    _, history = store.snapshot(cursor)
    events = [event for _, event in history]
    assert {event["id"] for event in events} == {f"upload:{key}"}
    assert events[1]["progress"] == 50
    assert [event["state"] for event in events] == [
        "uploading", "uploading", *(["processing"] if outcome != "cancelled" else []), outcome,
    ]
    store.publish(f"upload:{key}", "upload", "uploading")
    assert [event["state"] for _, event in store.snapshot(None)[1]] == [outcome]
