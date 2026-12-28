# ZIP Review and Fixes

## What was verified
- The uploaded `backend/.env` contained the correct project URL and the active Supabase publishable key at the time this archive was reviewed. The key matched the active publishable key returned for project `xekoqkkeukhuptxpbhqy`.
- The Supabase project was `ACTIVE_HEALTHY`.
- The live database contained all 9 expected public tables, with RLS enabled on all 9.
- The live database had 35 public-table RLS policies. Policies inspected for all 9 tables referenced `auth.uid()` in ownership checks.
- The private `receipts` Storage bucket existed with a 10 MB limit and the expected image/PDF MIME types.
- Supabase's current issue check returned one warning: leaked-password protection is disabled. This is an Auth dashboard setting and was not changed here.

## Changes made
- Backend configuration now loads `backend/.env` using an absolute path derived from the source file, so it no longer depends on which directory starts Python/uvicorn.
- The backend now rejects a Supabase secret key or legacy `service_role` JWT if it is mistakenly supplied as `SUPABASE_ANON_KEY`.
- Replaced the real-looking API key and secret values in `.env.example` files with placeholders.
- Removed actual `.env` files from this shareable ZIP. Recreate local files from the examples; do not share them.
- Added regression tests for the environment-file path and API-key safety.

## Local setup after extracting
1. Copy `backend/.env.example` to `backend/.env`.
2. Copy `apps/web/.env.example` to `apps/web/.env.local`.
3. Put your Supabase publishable key in both files under the existing variable names. Do not use an `sb_secret_` or `service_role` key.
4. Generate a separate random `SECRET_KEY` (32+ characters) in `backend/.env`. It is an application signing secret, not a Supabase API key.
5. Restart the backend and frontend after saving environment files.

## Tests run against this ZIP
- Backend: 18 passed, 10 skipped. The skipped tests are legacy SQLite/local-JWT tests marked as superseded by Supabase Auth + RLS.
- Python compile check: passed.
- Frontend build/typecheck: not run in this environment because the available Node 22.16.0 is below this repository's documented minimum of Node 22.22.2. Run `npm ci`, `npm run typecheck`, `npm test`, and `npm run build` after upgrading Node to a supported version.

## Important security note
The uploaded archive contained an `sb_secret_`-prefixed value in the application `SECRET_KEY` setting and template. If that value was a real Supabase secret API key, treat it as exposed and rotate/revoke it in Supabase Project Settings → API Keys. The corrected ZIP does not contain that value.
