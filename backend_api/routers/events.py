"""Server-sent notifications for the dashboard."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from backend_api.events import events

router = APIRouter()


async def notifications(last_id: str | None):
    cursor = int(last_id) if last_id and last_id.isascii() and last_id.isdigit() and len(last_id) <= 20 else None
    yield ": connected\n\n"
    heartbeat = 0
    while True:
        cursor, rows = events.snapshot(cursor)
        for seq, event in rows:
            yield f"id: {seq}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
        heartbeat += 1
        if heartbeat == 30:
            heartbeat = 0
            yield ": keep-alive\n\n"
        await asyncio.sleep(.5)


@router.get("/events", response_class=StreamingResponse)
async def event_stream(request: Request):
    return StreamingResponse(notifications(request.headers.get("last-event-id")),
                             media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
