> **Historical snapshot:** This document records an earlier implementation/verification state. Do not treat its results as fresh acceptance evidence. The current status is in `SMARTSPEND_FINAL_PHASE_0-4_ACCEPTANCE_REPORT.md` (2026-12-22).\n\n# Phase 0–4 Financial Modules Implementation — 2026-12-21

## Implemented in this build

The five previously missing financial modules now have authenticated FastAPI routes backed by the Supabase Data API. Every request uses the verified caller's Supabase JWT and includes `user_id` filters; Supabase RLS remains the final row-level authorization boundary. No service-role key is used for user-data operations.

### Budgets
- `GET /budgets`: list budgets with spent, remaining, percentage, over-budget flag, and configured warning thresholds reached.
- `POST /budgets`: create overall or category budget.
- `PATCH /budgets/{id}` and `DELETE /budgets/{id}`.
- Validates amount, dates, category ownership/availability, and threshold range.

### Savings goals
- `GET /goals`: progress, remaining amount, completion state, and required monthly contribution estimate when a target date exists.
- `POST /goals`, `PATCH /goals/{id}`, `DELETE /goals/{id}`.
- `POST /goals/{id}/contributions` safely increments progress and rejects contributions exceeding the target.

### Recurring payments
- `GET /recurring-payments`, `POST /recurring-payments`, `PATCH /recurring-payments/{id}`, `DELETE /recurring-payments/{id}`.
- Supports daily, weekly, monthly, quarterly, yearly schedules and active/paused/cancelled status.
- Enforces weekly/monthly day requirements and date bounds.

### Receipts
- `GET /receipts`, `POST /receipts`, `PATCH /receipts/{id}`, `DELETE /receipts/{id}`.
- Validates file metadata, 10 MB maximum, allowed MIME types, and requires the storage path to be prefixed by the authenticated user's UUID.
- - React receipt workflow uploads files to a private Supabase Storage bucket, then creates user-scoped receipt metadata.
- Added `supabase/migrations/20261221140000_receipts_private_storage.sql` to create the private `receipts` bucket (10 MB, JPG/PNG/WEBP/PDF) and owner-folder Storage policies.
- Receipt deletion removes the Storage object and then its metadata.
- OCR extraction is still not implemented; receipt records remain in `processing` until an OCR worker/provider is configured.

### Notifications
- `GET /notifications` with unread filter and pagination, unread count.
- `POST /notifications`, `PATCH /notifications/{id}/read`, `POST /notifications/read-all`, `DELETE /notifications/{id}`.
- The notification inbox supports unread state and mark-read actions. On inbox fetch, the backend idempotently generates in-app alerts for budget thresholds, recurring payments due within three days, and completed goals. This is request-triggered (not a background scheduler); push/email delivery and goal milestone alerts are not implemented.

## Frontend workflows added in this build
- Added sidebar navigation and responsive workspace views for all five modules.
- Budgets: create, list, spend progress, delete.
- Savings goals: create, list progress, add contributions, delete.
- Recurring payments: create, list, pause/resume, delete.
- Receipts: upload, list status, delete stored file and metadata.
- Notifications: list, mark one read, mark all read.
- Added private receipt Storage migration and `VITE_SUPABASE_RECEIPTS_BUCKET` configuration.

## Verification performed
- `python -m compileall -q backend/app`: passed.
- `pytest -q backend/tests`: **5 passed, 10 skipped**.
- The 10 skipped tests are pre-existing tests for the superseded local SQLite/local-JWT architecture and are not counted as passing.
- Frontend dependency installation (`npm ci --no-audit --no-fund`) did not finish before the 5-minute execution timeout. The runtime was Node 22.16.0, while the installed lockfile's jsdom/undici dependency engine declarations require a newer Node 22 patch. Therefore frontend typecheck, test, lint, and production build remain unverified.

## Remaining work before Phase 0–4 acceptance
1. Apply the new receipt Storage migration to the Supabase project and verify upload/read/delete with a real authenticated user. The bucket is not created in the live project by this local code change.
2. Configure an OCR worker/provider if automatic receipt extraction is required; current receipt status is metadata/storage only.
3. Add goal milestone notifications and a scheduled/background notification runner; current alerts are generated when the notification inbox is requested.
4. Re-run frontend install/typecheck/tests/lint/build using Node 22.22.2+ (the current Node 22.16.0 does not satisfy jsdom/undici lockfile engine declarations, and `npm ci` timed out).
5. Run live two-user RLS isolation tests and end-to-end transaction/auth workflows against a controlled test project. No live isolation claim is made by this build.
6. Reconcile the full Phase 0–4 RTM and acceptance report after remaining tests.

Phase 5–14 source areas were not intentionally changed.

## Supabase dashboard action required for receipts
The migration is included but has not been applied to the live project. Apply it through the project's migration workflow (or paste its SQL into the Supabase SQL Editor) before using receipt uploads. The bucket must remain private. Set `VITE_SUPABASE_RECEIPTS_BUCKET=receipts` in the frontend environment. Do not create a public bucket or expose a service-role key in the frontend.
