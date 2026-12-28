# SmartSpend AI

SmartSpend AI is a personal-finance application built with React, TypeScript, Vite, FastAPI and Supabase.

> **Acceptance note:** This archive contains the SmartSpend AI web dashboard, FastAPI backend, Capacitor Android project, Supabase migrations, and implementation records through Phase 13. Historical phase reports describe checks performed at the time they were written; they are not substitutes for the fresh verification results in `FINAL_PROJECT_AUDIT_REPORT.md`.

## Stack and architecture

- Frontend: React 18, TypeScript, Vite, Tailwind CSS and Lucide.
- API: FastAPI and Pydantic.
- Identity: Supabase Auth. The browser signs users in with Supabase and sends the Supabase access token to FastAPI.
- Data access: FastAPI verifies the token with Supabase Auth and forwards the caller's token to Supabase PostgREST. User-owned records are protected by Supabase RLS.
- Local SQLAlchemy/SQLite code remains for legacy development paths and tests. It is not the authoritative user-data store when Supabase is configured.

## Prerequisites

- Python 3.11+ (Python 3.13 was used for the latest local backend test run).
- Node.js **22.22.2+ within Node 22**, or **24.15.0+ within Node 24**. The locked `jsdom` and `undici` packages require these minimum versions.
- npm compatible with the installed Node release.
- A Supabase project with the migrations applied.

## Run locally (Windows PowerShell)

### 1. Configure and start the backend

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and set `SUPABASE_URL`, `SUPABASE_ANON_KEY` (your `sb_publishable_...` key or legacy `anon` key), and a unique `SECRET_KEY` (at least 32 random characters). The backend now resolves `backend/.env` from its own source location, regardless of which folder starts the process. Do not use a Supabase `sb_secret_` or legacy `service_role` key for application requests.

Start the API:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: `http://127.0.0.1:8000/docs`.

### 2. Configure and start the frontend

Open another terminal:

```powershell
cd apps/web
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Edit `apps/web/.env.local` with the same Supabase project URL and publishable/anon key. The frontend runs at `http://localhost:5173`. After both environments are configured and dependencies installed, you can start both services and open Brave by running `./start_smartspend.ps1` from the project root.

## Quality checks

Backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m compileall -q app tests
python -m pytest -q
```

Frontend:

```powershell
cd apps/web
npm run typecheck
npm run lint
npm test
npm run build
```

Run frontend checks only after `npm ci` completes successfully on a supported Node version.

## Supabase verification

- Apply SQL files in `supabase/migrations/` in filename order using Supabase CLI or the Supabase SQL Editor.
- `verify_migrations.py` performs read-only REST checks. Set `SUPABASE_URL` and `SUPABASE_ANON_KEY` in the local environment. Set `SUPABASE_SERVICE_ROLE_KEY` only locally if bucket metadata verification is required.
- `storage_rls_test.py` performs live two-user Storage tests. Set the two test users' email/password values using the `SMARTSPEND_TEST_USER_A_*` and `SMARTSPEND_TEST_USER_B_*` environment variables. The script creates a uniquely named temporary receipt and attempts cleanup.
- Never commit or share `.env`, `.env.local`, service-role keys, database passwords, real user passwords, or local databases.

## Financial behaviour

- Income increases the selected account balance; expenses decrease it.
- Transfers are stored as a linked debit/credit pair and are not counted as income or expense.
- Refunds must reference the user's own original expense, return to the same account/currency, and cannot exceed the unrefunded amount.
- Account balances are derived from the opening balance and transaction records.


## Phase 6 — Reports and data exchange

The web workspace includes **Reports & Import**:
- Choose a date range and generate income, expense, net cash-flow and transaction-count summaries.
- Review monthly trends and category spending.
- Import UTF-8 CSV transactions (income/expense only) with duplicate skipping and row validation.
- Export the user's transaction history to CSV.
- Use **Print / Save PDF** to create a PDF from the report in the browser.

See `PHASE_6_IMPLEMENTATION_REPORT.md` and `docs/phase6_transactions_template.csv` for details and the import format. Excel files should be saved as UTF-8 CSV before importing.


## Mobile app — Capacitor Android

The companion mobile source is in `apps/mobile/`. See `apps/mobile/README.md` and `PHASE_7_IMPLEMENTATION_REPORT.md`.

### Run the mobile app on Android

1. Install Node.js 22.22.2+ (Node 24.15.0+ is also supported by the web workspace) and install Expo Go on the Android phone, or prepare an Android emulator.
2. Start the backend from `backend` with `python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`.
3. In `apps/mobile`, copy `.env.example` to `.env` and set the same Supabase project URL and public anon/publishable key as the web app. For a physical phone, set `EXPO_PUBLIC_API_URL` to the laptop's LAN IPv4 address (for example `http://192.168.1.20:8000`); for Android emulator use `http://10.0.2.2:8000`.
4. Run `npm install`, then `npx expo start`. Scan the QR code with Expo Go, or press `a` for the Android emulator.

Do not use a Supabase service-role/secret key in the mobile app. The mobile app requires the backend and Supabase project to be reachable over the same network.

## Phase 8 — AI transaction categorization

Phase 8 adds an ML-assisted category suggestion to the web and mobile transaction forms. It uses TF-IDF text features and Logistic Regression, returns a confidence score and alternatives, and allows the user to keep or change the suggestion. User corrections are stored as private, user-scoped feedback for later predictions.

Before using persistent correction feedback, apply `supabase/migrations/20261223190000_transaction_category_feedback.sql` to the Supabase project configured by your existing environment files. Follow `PHASE_8_SETUP_AND_TESTING.md` for the complete Phase 8 setup and test instructions. The AI suggestion is optional; manual category selection remains available.


## Phase 11 — OCR and voice-based expense input

Phase 11 adds local Tesseract OCR for private receipt files, receipt-to-expense review/confirmation, same-day duplicate warnings, browser voice recognition, and mobile keyboard dictation with authenticated natural-language parsing. It reuses the existing `receipts` table and private Storage bucket; no database migration or new API secret is required. Install the updated backend requirements and the Tesseract Windows application before testing OCR. See `PHASE_11_IMPLEMENTATION_REPORT.md` and `PHASE_11_SETUP_AND_TESTING.md` for setup, API details, limitations and acceptance checks.


## Phase 13 — Testing, security and production deployment

Phase 13 adds a production Docker image, Render Blueprint, Vercel SPA configuration, production CORS/startup safeguards, health/readiness endpoints and GitHub Actions checks for backend, web, mobile and dependency audits.

Deployment is **not automatic**: configure hosting-provider environment variables and a production Supabase project using `PHASE_13_RELEASE_RUNBOOK.md`. The `.env` files are local configuration and are not modified by this phase. Public deployment, live production RLS, backups/restore, measured latency and demo recording remain release-owner verification steps.


## Website + standalone Android APK distribution

A separate animated public landing/download site is included in `apps/website/`. It has responsive layouts, hover effects, entrance reveals, subtle 3D card motion, micro-interactions, scroll parallax and reduced-motion support. See `ANDROID_APK_AND_WEBSITE_RELEASE_GUIDE.md` for EAS APK generation, production API configuration, website deployment and release steps. The actual APK must be built with the project owner's EAS account and production environment, then placed in `apps/website/public/downloads/smartspend-ai.apk`.
