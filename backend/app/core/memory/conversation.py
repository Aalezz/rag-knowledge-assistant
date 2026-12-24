"""Conversation history in Redis, shared by all workers and expiring on its own."""
import json

from redis.asyncio import Redis


class ConversationMemory:
    def __init__(self, redis: Redis, ttl: int, turns: int):
        self._redis, self._ttl, self._messages = redis, ttl, turns * 2

    async def get(self, session_id: str) -> list[dict]:
        return [json.loads(m) for m in await self._redis.lrange(f"session:{session_id}", -self._messages, -1)]

    async def append(self, session_id: str, question: str, answer: str) -> None:
        key = f"session:{session_id}"
        turn = [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.rpush(key, *[json.dumps(m, ensure_ascii=False) for m in turn])
            pipe.ltrim(key, -self._messages, -1)
            pipe.expire(key, self._ttl)
            await pipe.execute()

    async def clear(self, session_id: str) -> None:
        await self._redis.delete(f"session:{session_id}")
