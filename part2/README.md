# Lab queue

From this directory, install the development dependencies and run the supplied tests.

```sh
python -m pip install -r requirements-dev.txt
pytest
```

The two Redis integration tests run when `REDIS_TEST_URL` is set. Use a test instance and install `requirements-runtime.txt` into the test environment first.

```sh
python -m pip install -r requirements-runtime.txt
REDIS_TEST_URL=redis://127.0.0.1:16379/0 pytest
```

Set the host port in the ignored `.env` file. The application uses port 8000 internally. In Compose, its working directory is `/`, so `DATA_DIR=./data` resolves to the volume at `/data`.

```sh
cp -n .env.example .env
# Set APP_PORT=8000 in .env, then choose one experiment below.
docker compose -p queue-single -f compose.single.yaml up -d --build
curl http://localhost:8000/health
curl -H 'Content-Type: application/json' -d '{"name":"Sara"}' http://localhost:8000/join
curl -X POST http://localhost:8000/next
docker compose -p queue-single -f compose.single.yaml down
```

The Postman collection in `postman/` contains the same requests. Set its `baseUrl` to your published port.

## Three replicas

Start each concurrency run with an empty queue. A new Compose project name creates a separate volume. Leave the project namespace unchanged for the persistence experiment.

```sh
docker compose -p queue-file up -d --build --scale app=3
docker compose -p queue-file ps
python tools/concurrent_join.py --url http://localhost:8000 --drain
docker compose -p queue-file logs proxy
docker compose -p queue-file down
```

The baseline is commit `1f25382`. Open it in a separate worktree, put the desired host port in its own `.env`, and use a different Compose project name. Run the same workload and compare the number of unique positions and names returned by drain. The nginx log records the upstream selected for each request.

## Redis and Prometheus

```sh
docker compose -p queue-redis -f compose.redis.yaml up -d --build --scale app=3
python tools/concurrent_join.py --url http://localhost:8000 --drain
docker compose -p queue-redis -f compose.redis.yaml down
docker compose -p queue-monitor -f compose.redis.yaml -f compose.monitor.yaml up -d --build --scale app=3
python tools/concurrent_join.py --url http://localhost:8000 --drain
docker compose -p queue-monitor -f compose.redis.yaml -f compose.monitor.yaml down
```

Prometheus is reachable at `http://localhost:9090` by default. The Targets page should show three app replicas and one Redis exporter. The monitoring stack exposes metrics directly on each app replica through Docker DNS. Redis AOF uses `everysec`. A sudden failure can lose roughly one second of acknowledged changes under normal conditions.

| Signal | PromQL |
|---|---|
| Request rate | `sum(rate(http_requests_total{route!="/metrics"}[1m]))` |
| 4xx and 5xx rates | `sum by (status) (rate(http_requests_total{status=~"4..\|5.."}[1m]))` |
| Mean HTTP latency | `sum(rate(http_request_duration_seconds_sum{route!="/metrics"}[1m])) / sum(rate(http_request_duration_seconds_count{route!="/metrics"}[1m]))` |
| HTTP latency p95 | `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{route!="/metrics"}[1m])))` |
| Redis operation latency | `histogram_quantile(0.95, sum by (le, operation) (rate(queue_database_duration_seconds_bucket[1m])))` |
| Redis operation errors | `sum by (operation) (rate(queue_database_errors_total[1m]))` |
| Shared queue depth | `max(queue_length)` |
| App targets and exporter | `up` |
| Redis connectivity | `redis_up` |
| Redis resource metrics | `redis_connected_clients`, `redis_memory_used_bytes` |

Stop only the Redis service to observe `503 unavailable` on queue operations and `redis_up == 0`. Start Redis again to check recovery. `up{job="db"}` reports whether Prometheus can scrape the exporter. Plain `down` preserves volumes.
