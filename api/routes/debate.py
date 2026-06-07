"""
DebateForge — Debate Routes
POST /api/v1/debate         — run full debate, return result
GET  /api/v1/debate/stream  — SSE stream of live debate
GET  /api/v1/debate/{id}    — retrieve past debate
GET  /api/v1/debates        — list recent debates
"""
import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from api.debate_engine import DebateEngine

router = APIRouter()


class DebateRequest(BaseModel):
    question: str
    domain: str = "general"
    rounds: int = 2


class DebateStreamRequest(BaseModel):
    question: str
    domain: str = "general"
    rounds: int = 2


def get_engine() -> DebateEngine:
    api_key = os.getenv("QWEN_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=500, detail="QWEN_API_KEY not configured")
    return DebateEngine(api_key=api_key)


@router.post("/debate")
async def run_debate(req: DebateRequest):
    """
    Run a full adversarial debate and return the complete structured result.
    Use /debate/stream for real-time streaming.
    """
    engine = get_engine()
    try:
        result = engine.run(
            question=req.question,
            domain=req.domain,
            rounds=req.rounds,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/debate/stream")
async def stream_debate(question: str, domain: str = "general", rounds: int = 2):
    """
    Stream the live debate as Server-Sent Events.
    Each event is a JSON object: {event, agent, content}.

    Connect from the frontend with:
        const es = new EventSource('/api/v1/debate/stream?question=...')
        es.onmessage = (e) => { const msg = JSON.parse(e.data); ... }
    """
    engine = get_engine()

    def event_generator():
        for chunk in engine.run_stream(
            question=question,
            domain=domain,
            rounds=rounds,
        ):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/debate/{debate_id}")
async def get_debate(debate_id: str):
    """Retrieve a past debate by ID."""
    engine = get_engine()
    debate = engine.redis.get_debate(debate_id)
    if not debate:
        raise HTTPException(status_code=404, detail=f"Debate {debate_id} not found")
    return debate


@router.get("/debates")
async def list_debates(limit: int = 20):
    """List recent debate IDs."""
    engine = get_engine()
    debate_ids = engine.redis.list_recent_debates(limit=limit)
    return {"debates": debate_ids, "count": len(debate_ids)}
