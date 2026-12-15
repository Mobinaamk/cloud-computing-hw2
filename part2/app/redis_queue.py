"""Redis-backed FIFO queue, with optional instrumentation."""

import os
from contextlib import nullcontext

import redis

from app.queue import validate_name
from app.server import BackendUnavailable, serve


class RedisQueue:
    def __init__(self, client, key, metrics=None):
        self.client = client
        self.key = key
        self.metrics = metrics

    def _execute(self, operation, command, *args):
        timer = self.metrics.database(operation) if self.metrics else nullcontext()
        with timer:
            try:
                return command(self.key, *args)
            except redis.RedisError as error:
                raise BackendUnavailable from error

    def join(self, name):
        return self._execute("join", self.client.rpush, validate_name(name))

    def take(self):
        name = self._execute("next", self.client.lpop)
        if name is None:
            raise LookupError("empty")
        return name

    def length(self):
        return self._execute("length", self.client.llen)


def main():
    metrics = None
    if os.getenv("QUEUE_METRICS") == "1":
        from app.metrics import Metrics

        metrics = Metrics()
    client = redis.Redis.from_url(
        os.getenv("REDIS_URL", "redis://redis:6379/0"),
        decode_responses=True,
        socket_timeout=1,
        socket_connect_timeout=1,
        retry=redis.retry.Retry(redis.backoff.NoBackoff(), 0),
    )
    queue = RedisQueue(client, os.getenv("REDIS_QUEUE_KEY", "lab-queue"), metrics)
    if metrics is not None:
        metrics.queue_length = queue.length
    serve(
        "0.0.0.0",
        int(os.getenv("PORT", "8000")),
        "/data",
        backend=(queue.join, queue.take),
        metrics=metrics,
    )


if __name__ == "__main__":
    main()
