"""Metrics for the Redis-backed queue."""

from contextlib import contextmanager
from time import perf_counter

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

from app.server import BackendUnavailable


class Metrics:
    def __init__(self):
        self.registry = CollectorRegistry()
        labels = ("method", "route", "status")
        self.requests = Counter("http_requests", "HTTP responses", labels, registry=self.registry)
        self.latency = Histogram(
            "http_request_duration_seconds", "HTTP response time", labels,
            registry=self.registry,
        )
        self.db_errors = Counter(
            "queue_database_errors", "Redis operation errors", ("operation",),
            registry=self.registry,
        )
        self.db_latency = Histogram(
            "queue_database_duration_seconds", "Redis operation time", ("operation",),
            registry=self.registry,
        )
        self.depth = Gauge("queue_length", "Shared Redis queue length", registry=self.registry)
        self.depth.set_function(self._read_depth)

    def _read_depth(self):
        try:
            return self.queue_length()
        except BackendUnavailable:
            return float("nan")

    @contextmanager
    def request(self, handler):
        route = handler.route
        if route not in {"/health", "/join", "/next", "/metrics"}:
            route = "unknown"
        start = perf_counter()
        try:
            yield
        finally:
            labels = (handler.command, route, str(handler.status))
            self.requests.labels(*labels).inc()
            self.latency.labels(*labels).observe(perf_counter() - start)

    @contextmanager
    def database(self, operation):
        start = perf_counter()
        try:
            yield
        except BackendUnavailable:
            self.db_errors.labels(operation).inc()
            raise
        finally:
            self.db_latency.labels(operation).observe(perf_counter() - start)

    def render(self):
        return generate_latest(self.registry), CONTENT_TYPE_LATEST
