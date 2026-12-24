import hashlib
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from redis import Redis

from app.config import Settings
from app.core.retrieval.dense import ChromaIndex
from app.core.text.arabic import tokenize
from app.main import create_app

REDIS_URL = os.environ.get("TEST_REDIS_URL", "redis://localhost:6379/15")


class FakeLLM:
    """Records what the pipeline sends and streams a scripted answer word by word."""

    model = "fake"

    def __init__(self):
        self.calls: list[tuple[str, list[dict]]] = []
        self.reply = "ثلاثون يومًا [1]"
        self.condensed = ""
        self.error: Exception | None = None

    async def stream(self, system, messages, usage):
        self.calls.append((system, messages))
        if self.error:
            raise self.error
        for i, word in enumerate(self.reply.split(" ")):
            yield word if i == 0 else " " + word
        usage.input_tokens += 100
        usage.output_tokens += 10

    async def complete(self, system, messages, usage):
        self.calls.append((system, messages))
        return self.condensed


class HashEmbedder:
    """Deterministic bag-of-words vectors, so ChromaDB is exercised without downloading a model."""

    def _vector(self, text):
        vector = [1e-6] * 64
        for token in tokenize(text):
            vector[int(hashlib.md5(token.encode()).hexdigest(), 16) % 64] += 1.0
        return vector

    def passages(self, texts):
        return [self._vector(t) for t in texts]

    queries = passages


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def settings(tmp_path):
    redis = Redis.from_url(REDIS_URL)
    redis.flushdb()
    redis.close()
    return Settings(_env_file=None, data_dir=str(tmp_path), redis_url=REDIS_URL, embedding_model="", max_upload_mb=1)


@pytest.fixture
def client(settings, llm, tmp_path):
    dense = ChromaIndex(str(tmp_path / "chroma"), HashEmbedder())
    with TestClient(create_app(settings, llm=llm, dense=dense)) as test_client:
        yield test_client


@pytest.fixture
def session():
    return uuid.uuid4().hex


# Invented policy text. It is not the wording of any real law.
POLICY = """سياسة الإجازات في شركة تجريبية

المادة الأولى: يستحق الموظف إجازة سنوية مدتها ثلاثون يومًا بعد إكمال سنة في الخدمة.

المادة الثانية: مدة فترة التجربة تسعون يومًا، ويجوز تمديدها باتفاق مكتوب.

المادة الثالثة: يقدم الموظف طلب العمل عن بُعد إلى مديره قبل أسبوع.
"""


@pytest.fixture
def policy(client):
    response = client.post("/api/v1/ingest", files={"file": ("policy.txt", POLICY.encode(), "text/plain")})
    assert response.status_code == 200, response.text
    return response.json()
