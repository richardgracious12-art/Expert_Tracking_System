# SmartSpend AI — Phase 0–9 delivery note

Phase 9 source integration has been added to the supplied Phase 0–8 archive.

## Added
- Per-user authenticated forecast and unusual-activity API routes.
- Forecast and alert summaries in web and mobile UI.
- Minimum-history unavailable states.
- Chronological forecast baseline validation and MAE/RMSE response fields.
- Robust amount and first-seen-merchant review rules with explanatory messages.
- Reproducible fixed-seed synthetic comparison script for a linear-trend forecast alternative and Isolation Forest anomaly baseline.
- Phase 9 automated unit tests and setup documentation.

## Verification performed in this build environment
- Full backend suite: **31 passed, 10 skipped**.
- Phase 9 forecasting/anomaly unit tests: **4 passed**.
- FastAPI OpenAPI import check: both Phase 9 routes registered.
- Synthetic benchmark script executed successfully.
- Existing `.env` files and `.env.example` files were copied from the supplied archive without modification (SHA-256 comparison against the uploaded ZIP contents).

## Not verified here
- Web TypeScript/build and mobile TypeScript/Expo Doctor were not run: dependency installation was interrupted by the build environment's package-network restriction. Run the commands in `PHASE_9_SETUP_AND_TESTING.md` on the Windows laptop.
- Live Supabase API behaviour, actual user-history metrics, and device UI acceptance require testing in the user's configured environment.
- The synthetic benchmark is not a claim about real-world model accuracy. The live anomaly endpoint uses explainable rules; the Isolation Forest is an offline benchmark only. The forecast range is a planning range, not a statistically calibrated confidence interval.

Do not interpret the skipped backend tests as passed live integration tests.
