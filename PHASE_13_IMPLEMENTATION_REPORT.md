# Phase 13 — Release Engineering and Production Readiness

## Scope

This phase adds deployment scaffolding, backend operational protections, repeatable
performance probes, backup automation tooling and regression CI. It does **not**
claim that the public cloud deployment or account-level Supabase configuration
has occurred. Those steps require the project owner's provider accounts,
credentials, billing choices, DNS and explicit approval.

## Implemented in the source archive

### Deployment foundation
- `backend/Dockerfile`: Python 3.12 image, Tesseract OCR runtime, non-root user
  and container readiness health check.
- `render.yaml`: Render Docker service configuration. Provider secrets remain
  dashboard-managed. Redis and Sentry configuration are external variables.
- `apps/web/vercel.json`: Vite build/output configuration and SPA fallback.
- `.dockerignore` and `backend/.dockerignore`: exclude local/development files.
- `.github/workflows/ci.yml`: backend compile/tests/coverage artifact, web
  lint/typecheck/tests/build, mobile typecheck and dependency audits.

### Security and API protection
- Production startup rejects missing Supabase configuration, weak/local secret
  keys, non-HTTPS frontend origins, and production deployments without shared
  Redis rate limiting configuration.
- `backend/app/core/operations.py`: sliding-window in-memory limiter for local
  single-process development and atomic Redis/Lua limiter for shared production
  use. HTTP 429 includes `Retry-After`; health and CORS preflight are exempt.
- Redis errors fail closed with HTTP 503 rather than silently bypassing the
  limiter. `/health/ready` checks Redis availability in production.
- Request logging records only request ID, method, path (not query string),
  status and duration. Invalid request IDs are replaced. Bodies and auth headers
  are not logged.
- Optional Sentry initialization disables default PII collection.

### Performance testing
- `scripts/load_test.py` supports GET/HEAD, optional bearer token, concurrency,
  timeout and reports mean, median, P90, P95, P99, max latency, status counts
  and failures.
- The script is a measurement tool; no latency target is marked achieved without
  a representative staging measurement.

### Backup and recovery tooling
- `scripts/backup_database.py` creates PostgreSQL custom-format dumps, validates
  the dump TOC, restricts local file permissions, optionally encrypts using
  OpenSSL AES-256-CBC/PBKDF2 and optionally uploads to S3-compatible storage.
- `scripts/restore_database.py` validates the backup and requires an explicit
  `RESTORE_TARGET_ENV=staging` plus destructive confirmation. It refuses a
  production-target restore.
- `.github/workflows/database-backup.yml` defines a daily/manual encrypted
  offsite backup job. It requires repository secrets and variables to be set.
- Supabase managed backups/PITR still need to be enabled and verified in the
  owner's Supabase project; a restore rehearsal still needs a real staging DB.

### Tests and documentation
- Expanded `backend/tests/test_phase13_operations.py` covers health/readiness,
  rate-limit behaviour, Redis failure handling, request ID validation and
  query-string log privacy.
- `PHASE_13_OPERATIONS_GUIDE.md` explains Redis, Sentry, load testing, encrypted
  backup automation and staging restore setup.
- `PHASE_13_RELEASE_RUNBOOK.md`, `REQUIREMENT_TRACEABILITY_MATRIX.md`,
  `CHANGELOG.md` and this report document the remaining external acceptance gates.

## Verification performed in this archive workspace

- Backend tests: **49 passed, 10 skipped**. The 10 skipped tests remain skipped
  by the existing suite and are not counted as passes.
- Backend statement coverage: **63%** (`pytest --cov=app`). This is below the
  roadmap's >80% target; Phase 13 coverage acceptance is therefore not met.
- `python -m compileall -q app tests`: passed.
- Redis behaviour was tested with a fake Redis client for fail-closed paths;
  no live Redis service was available in this workspace.
- The scheduled backup workflow was syntax-reviewed but not executed against a
  real database or S3 bucket.
- Web/mobile CI, dependency audits, Docker image build, public cloud deployment,
  live Supabase RLS tests, production load tests and actual backup/restore were
  not run in this isolated workspace. The available Node runtime is v22.16.0,
  below the web package's declared Node >=22.22.2 requirement, and network access
  was unavailable for dependency installation.

## Remaining Phase 13 acceptance gates

1. Configure and connect a real Redis-compatible service; test shared limits
   across more than one backend worker/instance.
2. Increase backend coverage above 80% and frontend coverage above 70%; add
   missing mobile critical-flow tests and run the complete regression suite.
3. Run representative staging load tests and verify API/dashboard/mobile latency
   targets; optimize only from measured bottlenecks.
4. Configure Sentry and provider-side alert rules; verify alert delivery.
5. Configure GitHub backup secrets/variables and run the scheduled backup; verify
   encrypted S3 object, retention and restore into disposable staging.
6. Enable Supabase managed backup/PITR where supported and record a restore drill.
7. Deploy Render and Vercel, configure production secrets/domains/TLS and verify
   the main web/mobile user journey plus two-user authorization/RLS.
8. Record the demo video and capture screenshots using synthetic demo data.
9. Obtain a green CI run on the exact release commit and update evidence/statuses.

## Completion assessment

**Phase 13 is materially implemented in source but is not fully complete or
production-certified.** In particular, measured coverage is 63%, live Redis,
provider backup/restore, frontend/mobile CI, production deployment, production
performance/security evidence and the production user journey remain outstanding.
Do not move the roadmap exit criteria to complete until those gates have evidence.
