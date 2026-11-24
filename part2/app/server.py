"""HTTP API for the lab queue."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.queue import join, take


def serve(host: str, port: int, data_dir: str) -> None:
    path = Path(data_dir) / "queue.txt"

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status: int, text: str) -> None:
            body = text.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/health":
                self.reply(200, "ok")
            else:
                self.reply(404, "not found")

        def do_POST(self) -> None:
            if self.path == "/join":
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length < 0:
                        raise ValueError("invalid content length")
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                    position = join(path, payload["name"])
                except (ValueError, KeyError, TypeError):
                    self.reply(400, "invalid name")
                else:
                    self.reply(200, str(position))
            elif self.path == "/next":
                try:
                    name = take(path)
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
