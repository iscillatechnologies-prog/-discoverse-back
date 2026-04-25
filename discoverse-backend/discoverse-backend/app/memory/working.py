"""Redis-backed short-term working memory per conversation."""
from __future__ import annotations
import json
import redis.asyncio as redis
from app.core.config import get_settings

_client: redis.Redis | None = None


def get_client() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(get_settings().redis_url, decode_responses=True)
    return _client


async def push_message(conversation_id: str, role: str, content: str, max_len: int = 40) -> None:
    r = get_client()
    key = f"conv:{conversation_id}:history"
    await r.rpush(key, json.dumps({"role": role, "content": content}))
    await r.ltrim(key, -max_len, -1)
    await r.expire(key, 60 * 60 * 24)


async def get_history(conversation_id: str) -> list[dict]:
    r = get_client()
    key = f"conv:{conversation_id}:history"
    raw = await r.lrange(key, 0, -1)
    return [json.loads(x) for x in raw]
