import asyncio

import pytest
from fastapi import HTTPException

from app import main
from app.core.config import settings
from app.core.database import _normalize_asyncpg_url
from app.gateway.semantic_cache import SemanticCacheService
from app.providers.openai_compatible import _is_retryable_provider_failure
from app.providers.registry import ProviderRegistry
from app.workers import eval_worker


@pytest.mark.asyncio
async def test_health_identifies_postgres_failure(monkeypatch):
    class FailedSession:
        async def __aenter__(self):
            raise TypeError("database connection failed")

        async def __aexit__(self, exc_type, exc, traceback):
            return False

    monkeypatch.setattr(main, "AsyncSessionLocal", lambda: FailedSession())

    with pytest.raises(HTTPException) as error:
        await main.health()

    assert error.value.detail["dependency"] == "postgres"


@pytest.mark.asyncio
async def test_health_identifies_redis_failure(monkeypatch):
    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            return False

        async def execute(self, query):
            return None

    class FailedRedis:
        async def ping(self):
            raise TypeError("redis connection failed")

    async def get_failed_redis():
        return FailedRedis()

    monkeypatch.setattr(main, "AsyncSessionLocal", lambda: Session())
    monkeypatch.setattr(main, "get_redis", get_failed_redis)

    with pytest.raises(HTTPException) as error:
        await main.health()

    assert error.value.detail["dependency"] == "redis"


def test_asyncpg_database_url_maps_sslmode_to_ssl():
    url = _normalize_asyncpg_url(
        "postgresql+asyncpg://user:pass@db.example/tomato"
        "?sslmode=require&channel_binding=require"
    )

    assert url.drivername == "postgresql+asyncpg"
    assert dict(url.query) == {"ssl": "require"}


def test_asyncpg_database_url_preserves_explicit_ssl_and_other_drivers():
    asyncpg_url = _normalize_asyncpg_url(
        "postgresql+asyncpg://user:pass@db.example/tomato?ssl=require&sslmode=verify-full"
    )
    psycopg_url = _normalize_asyncpg_url(
        "postgresql+psycopg://user:pass@db.example/tomato"
        "?sslmode=require&channel_binding=require"
    )

    assert dict(asyncpg_url.query) == {"ssl": "require"}
    assert dict(psycopg_url.query) == {
        "sslmode": "require",
        "channel_binding": "require",
    }


def test_hosted_registry_orders_groq_before_gemini(monkeypatch):
    monkeypatch.setattr(settings, "ollama_enabled", False)
    monkeypatch.setattr(settings, "external_provider_enabled", True)
    monkeypatch.setattr(settings, "external_provider_name", "groq")
    monkeypatch.setattr(settings, "external_provider_base_url", "https://groq.test/v1")
    monkeypatch.setattr(settings, "external_provider_api_key", "test-groq-key")
    monkeypatch.setattr(settings, "external_provider_default_model", "openai/gpt-oss-20b")
    monkeypatch.setattr(settings, "gemini_enabled", True)
    monkeypatch.setattr(settings, "gemini_api_key", "test-gemini-key")
    registry = ProviderRegistry()

    assert registry.list_providers() == ["groq", "gemini"]
    assert [provider.name for provider in registry.get_candidates("auto")] == [
        "groq",
        "gemini",
    ]


@pytest.mark.parametrize(
    ("status_code", "message", "retryable"),
    [
        (429, "quota exceeded", True),
        (403, "RESOURCE_EXHAUSTED: quota reached", True),
        (400, "Invalid request", False),
        (503, "upstream unavailable", True),
    ],
)
def test_provider_quota_and_server_failures_are_retryable(
    status_code,
    message,
    retryable,
):
    assert _is_retryable_provider_failure(status_code, message) is retryable


@pytest.mark.asyncio
async def test_semantic_cache_model_failure_falls_through_to_miss(monkeypatch):
    cache = SemanticCacheService()
    rollback_calls = []

    async def fail_model():
        raise ImportError("model dependency is unavailable")

    class FakeSession:
        async def rollback(self):
            rollback_calls.append(True)

    monkeypatch.setattr(settings, "semantic_cache_enabled", True)
    monkeypatch.setattr(cache, "_embed", fail_model)

    assert await cache.get(
        FakeSession(),
        team_id="team-id",
        model_name="model",
        query_text="synthetic test",
    ) is None
    assert rollback_calls == [True]


@pytest.mark.asyncio
async def test_in_process_evaluation_worker_stops_cleanly(monkeypatch):
    started = asyncio.Event()
    never_finishes = asyncio.Event()

    async def worker():
        started.set()
        await never_finishes.wait()

    monkeypatch.setattr(settings, "evaluation_worker_enabled", True)
    monkeypatch.setattr(eval_worker, "evaluation_worker", worker)

    eval_worker.start_evaluation_worker()
    await started.wait()
    await eval_worker.stop_evaluation_worker()

    assert eval_worker._worker_task is None
