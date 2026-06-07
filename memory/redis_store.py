"""
DebateForge — RedisStore
Persistent memory using Alibaba Cloud ApsaraDB for Redis.
Stores debate history, agent beliefs, and user sessions.
"""
import json
import os
import redis


class RedisStore:
    """
    Wraps Redis for DebateForge's persistent memory needs.
    Connects to ApsaraDB for Redis on Alibaba Cloud.
    """

    DEBATE_TTL = 60 * 60 * 24 * 30   # 30 days
    SESSION_TTL = 60 * 60 * 24        # 24 hours

    def __init__(self):
        self.client = redis.Redis(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", 6379)),
            password=os.getenv("REDIS_PASSWORD", ""),
            ssl=os.getenv("REDIS_SSL", "false").lower() == "true",
            decode_responses=True,
        )

    def save_debate(self, debate_id: str, debate_data: dict) -> bool:
        """Persist a completed debate to Redis."""
        try:
            self.client.setex(
                f"debate:{debate_id}",
                self.DEBATE_TTL,
                json.dumps(debate_data),
            )
            # Add to the sorted set of all debates (score = timestamp)
            import time
            self.client.zadd("debates:index", {debate_id: time.time()})
            return True
        except redis.RedisError:
            return False

    def get_debate(self, debate_id: str) -> dict | None:
        """Retrieve a past debate."""
        try:
            raw = self.client.get(f"debate:{debate_id}")
            return json.loads(raw) if raw else None
        except redis.RedisError:
            return None

    def list_recent_debates(self, limit: int = 20) -> list[str]:
        """Return the most recent debate IDs."""
        try:
            return self.client.zrevrange("debates:index", 0, limit - 1)
        except redis.RedisError:
            return []

    def save_session(self, session_id: str, data: dict) -> bool:
        """Store a user session (question history, preferences)."""
        try:
            self.client.setex(
                f"session:{session_id}",
                self.SESSION_TTL,
                json.dumps(data),
            )
            return True
        except redis.RedisError:
            return False

    def get_session(self, session_id: str) -> dict | None:
        try:
            raw = self.client.get(f"session:{session_id}")
            return json.loads(raw) if raw else None
        except redis.RedisError:
            return None

    def health_check(self) -> bool:
        try:
            return self.client.ping()
        except redis.RedisError:
            return False
