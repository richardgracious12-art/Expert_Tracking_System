# Phase 9 — Setup and testing

No new environment variables and no database migration are required. Existing `.env` files are preserved.

## Start backend
From `backend` with the existing virtual environment active:
```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Start web
In a second PowerShell:
```powershell
cd "<project>\apps\web"
npm ci
npm run typecheck
npm run build
npm run dev -- --host 0.0.0.0
```
Open `http://localhost:5173` in Brave, sign in, and select **Forecast & Alerts**.

## Start mobile
In a third PowerShell:
```powershell
cd "<project>\apps\mobile"
npm ci
npx tsc --noEmit
npx expo-doctor
npx expo start --clear --lan
```
Open in the SDK-compatible Expo Go app. The home screen includes the financial-intelligence summary.

## API
- `GET /ai/financial-intelligence/forecast?months=3`
- `GET /ai/financial-intelligence/anomalies?days=30`

Both require the signed-in user's Supabase bearer token. Test via the apps or Swagger at `http://localhost:8000/docs`.

## Acceptance
- With fewer than 60 days or 10 expense records, forecast returns `available: false`.
- With fewer than 10 historical expense records, anomaly review returns `available: false`.
- Forecast has 1–3 monthly estimates and chronological backtest metrics when enough history exists.
- Anomaly results are review prompts only, never fraud claims.
- Web and mobile still permit normal transactions if AI endpoints are unavailable.

## Reproducible synthetic benchmark
From the project root, run `python ml/phase9_synthetic_benchmark.py`. It compares a moving-average forecast with a linear-trend alternative and reports Isolation Forest precision/recall/F1 on generated labelled examples. The results are synthetic only and must not be interpreted as real-user accuracy.
