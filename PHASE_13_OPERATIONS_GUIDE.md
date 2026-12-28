# Phase 13 Operations Guide

## Shared rate limiting

Local development defaults to an in-process sliding-window limiter. Production
startup now requires `RATE_LIMIT_BACKEND=redis` and `REDIS_URL`; the Redis Lua
script applies the sliding window atomically across backend workers/instances.
A Redis outage fails closed with HTTP 503 rather than silently disabling
protection. HTTP 429 responses include `Retry-After`. Health checks and CORS
preflight are exempt. Configure the Redis-compatible service in the hosting
provider and keep its URL in the provider secret store. Never put it in a
`VITE_*` variable. Configure `RATE_LIMIT_REQUESTS` and
`RATE_LIMIT_WINDOW_SECONDS` after observing legitimate traffic.

## Logs and error monitoring

Requests emit method, path (without query string), status, duration and a
validated request ID. Request bodies, query values and authorization headers
are deliberately not logged. Set `LOG_LEVEL` as needed. To enable Sentry,
configure `SENTRY_DSN` in the hosting provider; the SDK disables default PII
collection and samples traces at 10%. Provider-side alert rules and retention
still need to be enabled in the Sentry/hosting dashboards.

## Performance probe

Run the backend locally or against a staging API, then:

`python scripts/load_test.py --url http://127.0.0.1:8000/health --requests 500 --concurrency 20`

For authenticated staging endpoints, set `LOAD_TEST_BEARER_TOKEN` or pass
`--bearer-token`. The probe reports mean, median, P90, P95, P99, max latency,
status counts and failures. Use synthetic accounts and avoid production stress
tests without provider approval. Results are measurements, not automatic proof
that the roadmap latency targets are met.

## Encrypted PostgreSQL backups

Install PostgreSQL client tools (`pg_dump`, `pg_restore`) and OpenSSL. Set
`DATABASE_URL`, `BACKUP_ENCRYPTION_PASSPHRASE`, `BACKUP_S3_URI` and AWS CLI
credentials, then run `python scripts/backup_database.py`. The script verifies
the dump TOC, encrypts it with OpenSSL AES-256-CBC/PBKDF2, restricts local file
permissions, and optionally uploads to an S3-compatible bucket using server-side
encryption. Local retention defaults to 14 days. Production should use encrypted
offsite storage and least-privilege bucket credentials.

A scheduled GitHub Actions workflow is provided in
`.github/workflows/database-backup.yml`. Configure these repository secrets:
`BACKUP_DATABASE_URL`, `BACKUP_ENCRYPTION_PASSPHRASE`,
`BACKUP_AWS_ACCESS_KEY_ID`, `BACKUP_AWS_SECRET_ACCESS_KEY`; and variables:
`BACKUP_S3_URI`, `BACKUP_AWS_REGION`. The database credential must be read-only
where practical and limited to backup needs. Protect workflow access and rotate
credentials. The workflow does not activate Supabase managed backups/PITR.

For a disposable staging restore only, set `RESTORE_TARGET_ENV=staging`,
`RESTORE_DATABASE_URL`, `CONFIRM_DESTRUCTIVE_RESTORE=I_UNDERSTAND`, and the
backup passphrase if encrypted, then run:

`python scripts/restore_database.py backups/<backup-file>.dump.enc`

Follow with schema, row-count, auth and application smoke checks. The restore
helper refuses to run unless the target environment is explicitly staging.
Supabase managed backup/PITR settings must still be configured and verified in
the Supabase dashboard; source code cannot enable account-level backup plans or
certify a real restore.

## Deployment and acceptance gates requiring owner accounts

Render/Vercel/Supabase deployment, DNS/TLS, production environment secrets,
provider alerts, managed backup retention/PITR, live two-user RLS checks and
demo recording require the project owner's accounts and approval. The archive
contains no cloud credentials and does not claim those actions were completed.
