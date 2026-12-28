> **Historical snapshot:** This document records an earlier implementation/verification state. Do not treat its results as fresh acceptance evidence. The current status is in `SMARTSPEND_FINAL_PHASE_0-4_ACCEPTANCE_REPORT.md` (2026-12-22).\n\n# Phase 0–4 Verification Update — 2026-12-21

## Verified against the live Supabase project

Project: `xekoqkkeukhuptxpbhqy`

- Applied migration `receipts_private_storage` (version `20261221084602`).
- Verified `storage.buckets` contains `receipts` with `public = false`, a 10 MiB limit, and MIME allowlist `image/jpeg`, `image/png`, `image/webp`, `application/pdf`.
- Verified three Storage policies exist for authenticated users: INSERT, SELECT and DELETE. Each policy restricts objects to the first folder matching `auth.uid()`.
- Verified all nine public application tables have RLS enabled: `profiles`, `accounts`, `categories`, `transactions`, `budgets`, `goals`, `recurring_payments`, `receipts`, `notifications`.
- Verified policy counts per table: profiles 3; each of the other eight tables 4 (35 total).
- Supabase project issue checks returned no findings at warning severity; security, performance and health checks reported complete.

These checks verify schema and policy configuration, not authenticated object operations or cross-user behavior.

## Backend verification

- `python -m compileall -q backend/app`: passed.
- `pytest -q backend/tests`: **5 passed, 10 skipped**.
- The 10 skipped tests are legacy tests for the superseded local SQLite/local-JWT architecture. They are not counted as passes.

## Frontend verification blocker

The environment has Node `v22.16.0`; the lockfile resolves `jsdom@31.3.0` requiring `^22.22.2 || ^24.15.0 || >=26.0.0` and `undici@8.14.1` requiring `>=22.19.0`. `npm ci --no-audit --no-fund` timed out twice. An offline retry failed because the npm cache lacks required packages. Therefore typecheck, Vitest, ESLint and production build remain unverified. A compatible Node runtime and successful dependency install are required.

## Live Storage and RLS test limitation

The Storage bucket and policies are installed, but no real authenticated upload/download/delete was run. Two-user RLS isolation (including cross-user SELECT/INSERT/UPDATE/DELETE) has not been run because this environment does not have two controlled test-user sessions/tokens. Do not treat the SQL policy inspection as an end-to-end isolation test.

## OCR status

OCR is not implemented. The current receipt workflow validates metadata and stores files privately; records do not receive extracted merchant/date/total/tax/items. The requirements traceability matrix places OCR requirements FR-OCR-01 through FR-OCR-09 in Phase 11, not Phase 0–4. Automatic OCR should therefore be handled in its designated phase unless the project owner explicitly changes the phase boundary.

## Phase boundary discrepancy requiring explicit reconciliation

The current `REQUIREMENT_TRACEABILITY_MATRIX.md` assigns the five modules being implemented to later phases:

- Budgets: Phase 5 (FR-BUD-01 through FR-BUD-06)
- Savings goals: Phase 5 (FR-GOAL-01 through FR-GOAL-04)
- Recurring payments: Phase 6 (FR-REC-01 through FR-REC-03)
- Notifications: Phase 12 (FR-NOTIF-01 through FR-NOTIF-05)
- Receipt scanner/OCR: Phase 11 (FR-OCR-01 through FR-OCR-09)

This conflicts with describing these five modules as Phase 0–4 completion work. This update deliberately does not rewrite the RTM or claim those later-phase requirements are Phase 0–4. Phase 5–14 source areas were not intentionally changed in this verification pass.

## Acceptance status

**Phase 0–4 is not declared complete.** Remaining evidence required:

1. Compatible Node runtime, `npm ci`, `npm run typecheck`, `npm test`, `npm run lint`, `npm run build`.
2. Authenticated live Storage upload/download/delete test.
3. Two-user RLS isolation tests using controlled test identities, including cross-user negative cases.
4. Final reconciliation of the authoritative Phase 0–4 requirements and historical audit documents.

No production test users or receipt objects were created by this verification pass.
