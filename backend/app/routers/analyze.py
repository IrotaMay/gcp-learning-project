import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.models.request import AnalyzeRequest
from app.services.vertex_ai import stream_analysis

router = APIRouter(prefix="/api")


def _event_stream(question: str, sql: str, rows: list[dict], context: str):
    try:
        for token in stream_analysis(question, sql, rows, context):
            payload = json.dumps({"token": token, "done": False}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
        yield f"data: {json.dumps({'token': '', 'done': True})}\n\n"
    except Exception as e:
        error_payload = json.dumps({"error": str(e), "done": True})
        yield f"data: {error_payload}\n\n"


@router.post("/analyze")
def analyze(req: AnalyzeRequest):
    return StreamingResponse(
        _event_stream(req.question, req.sql, req.rows, req.context),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # nginx のバッファリング無効化
        },
    )
