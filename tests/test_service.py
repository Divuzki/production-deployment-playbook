import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from service.app import Metrics, make_handler
from service.config import Config


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ready = {"value": True}
        config = Config(host="127.0.0.1", port=0, environment="test", version="test-sha")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(config, Metrics(), cls.ready))
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=5) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode()

    def test_health_reports_version(self):
        status, body = self.get("/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"status": "ok", "version": "test-sha"})

    def test_ready_follows_flag(self):
        self.assertEqual(self.get("/ready")[0], 200)
        self.ready["value"] = False
        try:
            self.assertEqual(self.get("/ready")[0], 503)
            self.assertEqual(self.get("/health")[0], 200)  # liveness unaffected
        finally:
            self.ready["value"] = True

    def test_metrics_count_requests(self):
        self.get("/health")
        status, body = self.get("/metrics")
        self.assertEqual(status, 200)
        self.assertIn('http_requests_total{route="/health",status="200"}', body)

    def test_unknown_route_is_404(self):
        self.assertEqual(self.get("/nope")[0], 404)

    def test_config_reads_environment(self):
        import os
        old = dict(os.environ)
        os.environ.update({"PORT": "9000", "ENVIRONMENT": "staging", "APP_VERSION": "abc123"})
        try:
            config = Config.from_env()
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual((config.port, config.environment, config.version), (9000, "staging", "abc123"))


if __name__ == "__main__":
    unittest.main()
