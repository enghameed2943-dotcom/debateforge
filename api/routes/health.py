"""
DebateForge — Health Routes
GET /health       — basic health check
GET /health/full  — checks Qwen API + Redis connectivity
"""
import os
from fastapi import APIRouter
from memory.redis_store import RedisStore

router = APIRouter()


@router.get("")
async def health():
    return {"status": "ok", "service": "debateforge"}


@router.get("/full")
async def full_health():
    checks = {}

    # Redis check
    try:
        store = RedisStore()
        checks["redis"] = "ok" if store.health_check() else "unreachable"
    except Exception as e:
        checks["redis"] = f"error: {e}"

    # Qwen API key presence check
    checks["qwen_api_key"] = "configured" if os.getenv("QWEN_API_KEY") else "missing"

    all_ok = all(v in ("ok", "configured") for v in checks.values())
    return {"status": "ok" if all_ok else "degraded", "checks": checks}
