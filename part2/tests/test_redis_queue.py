"""Integration tests against an explicitly selected Redis test instance."""

from concurrent.futures import ThreadPoolExecutor
from os import getenv
from uuid import uuid4

import pytest

REDIS_TEST_URL = getenv("REDIS_TEST_URL")
pytestmark = pytest.mark.skipif(not REDIS_TEST_URL, reason="Set REDIS_TEST_URL for Redis integration")


@pytest.fixture
def queue():
    redis = pytest.importorskip("redis")
    from app.redis_queue import RedisQueue

    client = redis.Redis.from_url(REDIS_TEST_URL, decode_responses=True)
    key = f"hw2-test:{uuid4()}"
    try:
        yield RedisQueue(client, key)
    finally:
        client.delete(key)
        client.close()


def test_redis_validation_fifo_and_empty(queue):
    with pytest.raises(ValueError):
        queue.join("Ali\nSara")
    assert queue.length() == 0
    assert queue.join("  نگار  ") == 1
    assert queue.join("نگار") == 2
    assert queue.join("Sara") == 3
    assert queue.take() == "نگار"
    assert queue.take() == "نگار"
    assert queue.take() == "Sara"
    with pytest.raises(LookupError):
        queue.take()


def test_redis_concurrent_join_and_take(queue):
    names = [f"student-{i:03}" for i in range(200)]
    with ThreadPoolExecutor(max_workers=20) as executor:
        positions = list(executor.map(queue.join, names))
        removed = list(executor.map(lambda _: queue.take(), names))
    assert sorted(positions) == list(range(1, 201))
    assert sorted(removed) == names
    assert queue.length() == 0
