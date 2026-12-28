# Deploy and rollback runbook

## Deploy

1. CI builds the image tagged with the git SHA and smoke-tests it.
2. Deploy that exact tag to staging: `APP_VERSION=<sha> docker compose up -d`
   (or set `image` in Terraform to the same tag and apply).
3. Run `python scripts/smoke.py <staging-url>`. Do not proceed on failure.
4. Promote the same image tag to production. Never rebuild between
   staging and production; the artifact that passed is the artifact that
   ships.
5. Watch `/metrics` error counts and structured logs for the first
   15 minutes.

## Rollback

Rollback is redeploying the previous image tag. Images are immutable and
tagged by SHA, so the previous version is always one deploy command away:

```bash
APP_VERSION=<previous-sha> docker compose up -d
python scripts/smoke.py <url>
```

## Migrations

- Migrations run as a separate step before the new version takes traffic,
  never on container start, so replicas do not race each other.
- Every migration ships with a tested reverse, or is written to be
  backward compatible with the previous release (expand, migrate,
  contract). A rollback must not require a database restore.
- Destructive changes (dropping a column) wait one full release after the
  code stops using it.

## Health vs readiness

- `/health` is liveness only: process up, no dependency checks. Failing
  liveness restarts the container.
- `/ready` gates traffic: dependencies belong here. Failing readiness
  removes the replica from rotation without restarting it.
