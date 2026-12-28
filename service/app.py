import json
import logging
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .config import Config

log = logging.getLogger("service")


class Metrics:
    """Tiny in-process counters in Prometheus text format.

    Enough to see request volume and errors per route. In production this
    is where a real metrics client goes; the endpoint contract stays.
    """

    def __init__(self) -> None:
        self.requests: Counter = Counter()
        self.started_at = time.time()

    def record(self, route: str, status: int) -> None:
        self.requests[(route, status)] += 1

    def render(self) -> str:
        lines = ["# TYPE http_requests_total counter"]
        for (route, status), count in sorted(self.requests.items()):
            lines.append(f'http_requests_total{{route="{route}",status="{status}"}} {count}')
        lines.append("# TYPE process_uptime_seconds gauge")
        lines.append(f"process_uptime_seconds {time.time() - self.started_at:.0f}")
        return "\n".join(lines) + "\n"


def make_handler(config: Config, metrics: Metrics, ready: dict):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - stdlib handler API
            routes = {
                "/health": self._health,
                "/ready": self._ready,
                "/metrics": self._metrics,
                "/": self._index,
            }
            handler = routes.get(self.path)
            if handler is None:
                self._send(404, {"error": "not found"})
                return
            handler()

        def _health(self):
            # Liveness: the process is up. Never check dependencies here,
            # or a database blip restarts every replica at once.
            self._send(200, {"status": "ok", "version": config.version})

        def _ready(self):
            # Readiness: safe to receive traffic. Dependencies belong here.
            if ready["value"]:
                self._send(200, {"status": "ready", "environment": config.environment})
            else:
                self._send(503, {"status": "not ready"})

        def _metrics(self):
            body = metrics.render().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            metrics.record("/metrics", 200)

        def _index(self):
            self._send(200, {"service": "deployment-playbook", "version": config.version})

        def _send(self, status: int, payload: dict):
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            metrics.record(self.path, status)
            log.info(json.dumps({"route": self.path, "status": status,
                                 "environment": config.environment}))

        def log_message(self, *args):  # structured logs only, no stdlib noise
            pass

    return Handler


def serve(config: Config | None = None) -> None:
    config = config or Config.from_env()
    logging.basicConfig(level=config.log_level, format="%(message)s")
    ready = {"value": True}
    server = ThreadingHTTPServer((config.host, config.port),
                                 make_handler(config, Metrics(), ready))
    log.info(json.dumps({"event": "listening", "port": config.port,
                         "environment": config.environment, "version": config.version}))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        ready["value"] = False
        server.shutdown()


if __name__ == "__main__":
    serve()
