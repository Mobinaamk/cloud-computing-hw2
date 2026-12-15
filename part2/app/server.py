"""HTTP API for the lab queue."""

import json
import os
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from app.queue import join, take


class BackendUnavailable(Exception):
    """A queue backend could not complete an operation."""


def serve(host: str, port: int, data_dir: str, backend=None, metrics=None) -> None:
    path = Path(data_dir) / "queue.txt"

    enqueue, dequeue = backend or (partial(join, path), partial(take, path))

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status: int, text: str) -> None:
            self.send_body(status, text.encode("utf-8"), "text/plain; charset=utf-8")

        def send_body(self, status: int, body: bytes, content_type: str) -> None:
            self.status = status
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            self.dispatch(self.get_route)

        def do_POST(self) -> None:
            self.dispatch(self.post_route)

        def dispatch(self, handler) -> None:
            self.route = urlsplit(self.path).path
            self.status = 500
            if metrics is None:
                handler()
            else:
                with metrics.request(self):
                    handler()

        def get_route(self) -> None:
            if self.route == "/metrics" and metrics is not None:
                self.send_body(200, *metrics.render())
            elif self.route == "/health":
                self.reply(200, "ok")
            else:
                self.reply(404, "not found")

        def post_route(self) -> None:
            try:
                self.queue_route()
            except BackendUnavailable:
                self.reply(503, "unavailable")

        def queue_route(self) -> None:
            if self.route == "/join":
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length < 0:
                        raise ValueError("invalid content length")
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                    position = enqueue(payload["name"])
                except (ValueError, KeyError, TypeError):
                    self.reply(400, "invalid name")
                else:
                    self.reply(200, str(position))
            elif self.route == "/next":
                try:
                    name = dequeue()
                except LookupError:
                    self.reply(404, "empty")
                else:
                    self.reply(200, name)
            else:
                self.reply(404, "not found")

    with ThreadingHTTPServer((host, port), Handler) as server:
        server.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")
    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
