"""Smoke test a deployed instance: health, readiness, metrics, 404s.

Usage: python scripts/smoke.py https://staging.example.com
Exits non-zero on the first failed check so CI and deploy scripts can gate
on it.
"""

import json
import sys
import urllib.error
import urllib.request


def get(base: str, path: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(base + path, timeout=5) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()


def main() -> int:
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    checks = []
    status, body = get(base, "/health")
    checks.append(("health 200", status == 200 and json.loads(body)["status"] == "ok"))
    status, _ = get(base, "/ready")
    checks.append(("ready 200", status == 200))
    status, body = get(base, "/metrics")
    checks.append(("metrics exposed", status == 200 and "http_requests_total" in body))
    status, _ = get(base, "/does-not-exist")
    checks.append(("unknown route 404", status == 404))
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
