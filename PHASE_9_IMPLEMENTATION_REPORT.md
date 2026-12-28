# Phase 9 — Spending Forecast & Unusual Activity Review

## Delivered
- Authenticated endpoints: `GET /ai/financial-intelligence/forecast?months=1..3` and `GET /ai/financial-intelligence/anomalies?days=1..90`.
- Forecast uses a transparent 30-day moving-average baseline on daily expense totals, with chronological expanding-origin backtesting and MAE/RMSE.
- Forecasts are withheld until at least 60 days of history and 10 expense transactions are available.
- Anomaly review uses each user's own previous 180 days, robust median/MAD amount comparisons, and a first-seen-merchant signal. It labels results "Unusual for you — please review", never fraud.
- Web Forecast & Alerts workspace and mobile home financial-intelligence summary.
- No new environment variables or `.env` changes are required.

## Data and security
Both endpoints use the existing bearer-token dependency and filter transaction reads by the authenticated `user_id`. They query expense rows only. No cross-user model or data sharing is introduced.

## Interpretation and limitations
Forecasts are estimates, not guarantees. The live forecast endpoint currently uses the moving-average baseline; the linear-trend alternative is included in the reproducible synthetic benchmark but is not selected for live predictions. It does not claim seasonal or macroeconomic awareness. The displayed range is an illustrative planning range based on historical rolling absolute errors, not a statistically calibrated confidence interval. A calibrated confidence interval and real-user backtest metrics remain future validation work. Anomaly flags are review prompts; a new merchant or large expense can be legitimate. The model does not identify fraud.

## Synthetic benchmark (reproducible, not real-user performance)
Run `python ml/phase9_synthetic_benchmark.py`. The fixed-seed synthetic benchmark produced:
- 30-day expense total: moving-average baseline absolute error 1,872 minor units; linear-trend alternative 284 minor units, on one chronological synthetic holdout window.
- Isolation Forest on synthetic labelled high-amount outliers: precision 0.7727, recall 0.8500, F1 0.8095.
These figures are synthetic demonstrations only. They must not be presented as production performance or as measured accuracy on the user's transaction history. The live endpoint deliberately uses explainable robust rules for anomaly review; Isolation Forest is evaluated offline, not automatically used to label live transactions.

## Verification
Run `python -m pytest -q`. Also run web `npm run typecheck && npm run build` and mobile `npx tsc --noEmit && npx expo-doctor` on the target Windows machine. Live API and real-account behavior must be verified with the user's Supabase project; this archive build cannot validate external credentials or apply database changes.
