# Phase 0–4 Remediation Changelog

## Remediation build

- Added SQLAlchemy-backed persistent local data layer and SQLite development default.
- Added persistent account, category, transaction, user and password-reset records.
- Replaced active in-memory account/category/transaction/profile route storage.
- Added local registration, login, access/refresh token rotation and logout invalidation.
- Added password-change and profile endpoints.
- Added SMTP-backed password reset with hashed single-use token and expiry.
- Added Supabase Google OAuth initiation and provider-session exchange endpoints.
- Added account/category/transaction API CRUD and owner-scoped access.
- Added transfer and refund validation and balance calculations.
- Added refund-adjusted category totals endpoint.
- Replaced frontend health-check shell with responsive authenticated application screens.
- Added TypeScript strict mode, lint/typecheck scripts and CI updates.
- Corrected identified SQL migration/index/RLS policy defects.
- Added nine backend API integration tests.
- Reconciled the RTM using a unique-ID/primary-phase rule: 183 detailed IDs; 55 in Phases 0–4; updated the summary including a Phase 14 row; historical 187 count is unsupported by the detailed RTM.

## Known limitations

See `PHASE_0-4_REMEDIATION_STATUS.md`. In particular, the local ORM schema has not yet been aligned with the existing Supabase PostgreSQL schema and live RLS/provider flows have not been verified.
