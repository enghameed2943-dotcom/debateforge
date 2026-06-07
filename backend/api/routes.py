"""
API routes for DebateForge.
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from backend.debate.engine import DebateEngine
from backend.debate.schemas import DebateRequest, DebateResult
from backend.memory.redis_store import DebateMemory
import uuid

router = APIRouter()
engine = DebateEngine()
memory = DebateMemory()


@router.post("/debate", response_model=DebateResult)
async def start_debate(request: DebateRequest):
    """
    Start a full debate and return the complete result.
    Use /debate/{id}/stream for real-time streaming.
    """
    try:
        result = await engine.run(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/debate/{debate_id}/stream")
async def stream_debate(debate_id: str, question: str, domain: str = "general", max_rounds: int = 3):
    """
    Server-Sent Events stream for a live debate.
    The frontend subscribes to this endpoint to watch
    agents argue in real-time.
    """
    request = DebateRequest(question=question, domain=domain, max_rounds=max_rounds)

    async def event_generator():
        async for event in engine.stream(request, debate_id=debate_id):
            yield event

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/debate/{debate_id}", response_model=DebateResult)
async def get_debate(debate_id: str):
    """Retrieve a completed debate by ID."""
    result = await memory.get_debate(debate_id)
    if not result:
        raise HTTPException(status_code=404, detail="Debate not found")
    return result


@router.get("/debates")
async def list_debates(limit: int = 10):
    """List recent debates."""
    return await memory.list_debates(limit=limit)
