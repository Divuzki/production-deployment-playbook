# Production Deployment Playbook

A deliberately small service packaged the way I ship to production:
containerised, CI-tested, health-checked, observable, configured by
environment, and rollback is one command. The service is tiny on purpose;
the deployment shape around it is the point.

## Problem

Most deployment pain is not the app. It is rebuilding between staging and
production, config baked into images, health checks that restart every
replica when a dependency blips, and rollbacks that turn into archaeology.
This repo is the checklist, as code.

## What is here

- `service/` — stdlib-only HTTP service with `/health` (liveness),
  `/ready` (readiness), `/metrics` (Prometheus text), structured JSON
  logs, and config entirely from environment variables.
- `Dockerfile` — slim image, non-root user, built-in healthcheck.
- `docker-compose.yml` — staging/local run with the same image CI builds.
- `.github/workflows/ci.yml` — tests, image build tagged by git SHA, then
  a smoke test against the running container.
- `scripts/smoke.py` — post-deploy checks that exit non-zero on failure,
  so deploys can gate on them.
- `infra/main.tf` — infrastructure as code for the service shape: image
  tag, replicas, env config, health and readiness checks.
- `docs/runbook.md` — deploy, rollback, and migration rules.

## Run it

```bash
python -m service.app                 # http://127.0.0.1:8000/health
python scripts/smoke.py http://127.0.0.1:8000
python -m unittest discover -s tests -v

docker compose up --build             # same thing, containerised
```

## Design decisions

- **Build once, promote the tag.** CI tags images by git SHA; staging and
  production run the identical artifact. Rollback is redeploying the
  previous tag.
- **Liveness is not readiness.** `/health` never checks dependencies, so a
  database blip cannot restart every replica. `/ready` gates traffic.
- **Config from environment only.** One image, every environment; the
  version it reports comes from `APP_VERSION`.
- **Migrations are a deploy step**, backward compatible with the previous
  release, so rollback never needs a database restore. Details in the
  runbook.
- **Observable by default.** Structured logs and request metrics from the
  first deploy, not after the first incident.

## What I would do next

- Blue/green or canary promotion with automatic rollback on error rate.
- OpenTelemetry traces alongside logs and metrics.
- Image signing and a vulnerability scan gate in CI.
- Load test in CI with a latency budget, not just a smoke test.
