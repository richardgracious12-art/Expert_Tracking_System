# Phase 13 Production Release Runbook

## 1. Pre-release checks

1. Merge to `main` only after the GitHub Actions workflow is green.
2. Review backend and frontend coverage artifacts; the roadmap targets >80% backend and >70% frontend coverage. Current verified backend coverage in the archive workspace is 62%; this gate is not met. CI publishes the backend coverage artifact but the threshold must be achieved before sign-off.
3. Review dependency-audit findings and resolve high/critical issues before release.
4. Confirm all Supabase migrations have been applied and verified in a dedicated staging project.
5. Run the two-user RLS/storage test suite against staging. Verify User B cannot read, update, delete or obtain signed URLs for User A's records/files.
6. Test malformed CSVs, oversized uploads, unsupported MIME types, interrupted network requests and AI provider timeouts.
7. Record baseline API latency under representative test load. Record endpoint, sample size, median and P95; do not claim the <200 ms roadmap target without measurements.

## 2. Deploy backend to Render

1. Push the repository to a private or public GitHub repository without `.env`, `.env.local`, database files, service-role keys or personal test data.
2. In Render, create a Blueprint deployment from `render.yaml`.
3. Set `FRONTEND_ORIGIN` to the exact Vercel production origin(s), comma-separated. Do not use `*`.
4. Set `SUPABASE_URL`, `SUPABASE_ANON_KEY` and any optional AI/SMTP credentials in Render's environment dashboard.
5. Ensure `SECRET_KEY` is a generated unique secret (Render blueprint requests a generated value).
6. Deploy and wait for `/health/ready` to report `ready`.
7. Verify `/docs`, authentication, transaction creation, dashboard/report retrieval, receipt upload and AI calls using a dedicated staging account.

## 3. Deploy web frontend to Vercel

1. Import the repository into Vercel and set Root Directory to `apps/web`.
2. Use the Vite preset. `apps/web/vercel.json` defines `npm run build`, `dist` and SPA fallback.
3. Configure `VITE_API_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` and optional bucket setting in Vercel project environment variables.
4. Deploy a preview first. Test sign-in, session refresh, all major user journeys and API CORS.
5. Promote to production only after staging acceptance. Add the final Vercel domain to Render's `FRONTEND_ORIGIN` and redeploy backend if it changes.

## 4. Supabase production safeguards

- Use a dedicated production project; never repurpose the test project without an explicit migration/backup plan.
- Apply reviewed migrations through Supabase CLI or dashboard only after a backup and staging rehearsal.
- Confirm RLS is enabled on every user-owned table and policies are tested with two distinct users.
- Keep service-role keys server-side only; the app should use the public anon/publishable key plus user access tokens.
- Enable scheduled backups and point-in-time recovery where the selected Supabase plan supports it.
- Perform a documented restore rehearsal before declaring recovery readiness.
- Do not store production credentials in this repository.

## 5. Smoke test after deployment

- `GET https://<api-host>/health` returns HTTP 200 and `status=healthy`.
- `GET https://<api-host>/health/ready` returns HTTP 200 and `status=ready`.
- `GET https://<api-host>/docs` loads.
- Browser developer tools show no CORS, mixed-content or uncaught runtime errors.
- Sign up/sign in, create an account, create income and expense transactions, confirm balances, create a budget/goal, open reports, upload a receipt and exercise AI features.
- Verify a second user cannot access the first user's resources.
- Verify logout/session expiry and password reset.
- Check Render logs and Vercel function/build logs for errors; never paste secrets into issue reports.

## 6. Backups, monitoring and rollback

- Configure Supabase automated backups/PITR according to the plan and record retention settings.
- Configure provider alerts for failed deploys, health-check failures and resource exhaustion.
- Add an error-monitoring provider only after obtaining its DSN; configure it in the hosting dashboard, not `.env` committed to Git.
- For an application regression, roll back to the last known-good Render deployment and Vercel deployment. Database changes require a separately reviewed forward-fix or tested restore; do not assume application rollback reverses migrations.
- Record deployment IDs, commit SHA, migration versions, smoke-test evidence and rollback decision.

## 7. Demo data and recording

Use a dedicated demo account and synthetic names/transactions only. Do not seed fabricated transactions into real user accounts or production shared data. Record a 2–3 minute walkthrough covering sign-in, adding a transaction, dashboard, budgets/goals, reports, receipt/voice flow, mobile app and advanced Phase 12 features. Capture screenshots only from synthetic demo data.

## Release sign-off evidence

- [ ] CI passes on the exact release commit.
- [ ] Backend and frontend coverage targets met and reports retained.
- [ ] Dependency audit has no unresolved high/critical findings.
- [ ] Two-user RLS and storage tests pass on staging.
- [ ] Negative/error-path tests pass.
- [ ] API latency/P95 measurements attached.
- [ ] Render and Vercel production URLs work over HTTPS.
- [ ] Supabase backup configuration and restore rehearsal recorded.
- [ ] Monitoring and alerts configured.
- [ ] Main user journey passes in production.
- [ ] Demo video and screenshots captured.


## Shared Redis rate limiting and scheduled backups

Production startup requires `RATE_LIMIT_BACKEND=redis` and `REDIS_URL`. Configure
a Redis-compatible service in Render and set these values in the Render dashboard.
Do not scale backend instances until the shared store is connected and tested.

The scheduled workflow `.github/workflows/database-backup.yml` runs daily and
can also be dispatched manually. Configure repository secrets
`BACKUP_DATABASE_URL`, `BACKUP_ENCRYPTION_PASSPHRASE`,
`BACKUP_AWS_ACCESS_KEY_ID`, `BACKUP_AWS_SECRET_ACCESS_KEY` and repository variables
`BACKUP_S3_URI`, `BACKUP_AWS_REGION`. Run it manually once, confirm the encrypted
object appears in the bucket, and restore it into a disposable staging database.
This workflow does not replace Supabase managed backups/PITR.
