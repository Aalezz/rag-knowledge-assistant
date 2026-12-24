"""Exact-match answer cache. The key includes the index revision, so new documents invalidate old answers."""
import hashlib
import json

from redis.asyncio import Redis

from app.core.text.arabic import normalize


class AnswerCache:
    def __init__(self, redis: Redis, ttl: int):
        self._redis, self._ttl = redis, ttl

    @staticmethod
    def key(question: str, model: str, revision: int) -> str:
        text = " ".join(normalize(question).split())
        return "answer:" + hashlib.sha256(f"{revision}|{model}|{text}".encode()).hexdigest()

    async def get(self, key: str) -> dict | None:
        data = await self._redis.get(key)
        return json.loads(data) if data else None

    async def set(self, key: str, value: dict) -> None:
        await self._redis.setex(key, self._ttl, json.dumps(value, ensure_ascii=False))
