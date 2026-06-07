"""
Redis-backed debate memory using Alibaba Cloud ApsaraDB for Redis.
Stores full debate transcripts and enables cross-session retrieval.
"""
from __future__ import annotations
import json
import logging
from typing import Optional
from backend.debate.schemas import DebateResult
from backend.config import settings

logger = logging.getLogger(__name__)


class DebateMemory:
    """
    Debate persistence layer backed by Redis (Alibaba ApsaraDB).
    Falls back to in-memory dict if Redis is unavailable (dev mode).
    """

    def __init__(self):
        self._fallback: dict[str, dict] = {}
        self._redis = None
        self._init_redis()

    def _init_redis(self):
        try:
            import redis.asyncio as aioredis
            self._redis = aioredis.from_url(
                settings.REDIS_URL,
                password=settings.REDIS_PASSWORD or None,
                encoding="utf-8",
                decode_responses=True,
            )
            logger.info("Redis connection initialized (Alibaba ApsaraDB)")
        except Exception as e:
            logger.warning(f"Redis unavailable, using in-memory fallback: {e}")
            self._redis = None

    async def save_debate(self, result: DebateResult) -> None:
        key = f"debate:{result.debate_id}"
        data = result.model_dump_json()
        try:
            if self._redis:
                await self._redis.setex(key, 86400 * 30, data)  # 30 days TTL
            else:
                self._fallback[key] = json.loads(data)
        except Exception as e:
            logger.error(f"Failed to save debate {result.debate_id}: {e}")
            self._fallback[key] = json.loads(data)

    async def get_debate(self, debate_id: str) -> Optional[DebateResult]:
        key = f"debate:{debate_id}"
        try:
            if self._redis:
                raw = await self._redis.get(key)
                if raw:
                    return DebateResult.model_validate_json(raw)
            elif key in self._fallback:
                return DebateResult.model_validate(self._fallback[key])
        except Exception as e:
            logger.error(f"Failed to retrieve debate {debate_id}: {e}")
        return None

    async def list_debates(self, limit: int = 10) -> list[dict]:
        try:
            if self._redis:
                keys = await self._redis.keys("debate:*")
                results = []
                for key in keys[:limit]:
                    raw = await self._redis.get(key)
                    if raw:
                        data = json.loads(raw)
                        results.append({
                            "debate_id": data.get("debate_id"),
                            "question": data.get("question"),
                            "domain": data.get("domain"),
                            "created_at": data.get("created_at"),
                        })
                return results
            else:
                return [
                    {
                        "debate_id": v.get("debate_id"),
                        "question": v.get("question"),
                        "domain": v.get("domain"),
                        "created_at": v.get("created_at"),
                    }
                    for v in list(self._fallback.values())[:limit]
                ]
        except Exception as e:
            logger.error(f"Failed to list debates: {e}")
            return []
