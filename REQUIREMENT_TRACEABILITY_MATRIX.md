# SmartSpend AI - Requirement Traceability Matrix

## Overview
This matrix maps every requirement from the Software Requirements Specification to its corresponding development phase, implementation location, test case, and completion status.

## Status Legend

> **Counting rule (reconciled):** Each unique requirement ID is counted once. For multi-phase assignments (for example `2/13` or `4-6`), the first listed phase is the primary phase for the phase subtotal; later phases are supporting phases and are not counted again. The detailed table contains 183 unique requirement IDs. The historical 187 figure in earlier documents is not supported by this matrix.

> **Status warning:** The requirement status labels below are the original RTM snapshot and have not yet been fully re-evaluated against the remediation build. Do not interpret the 28 VERIFIED entries as current end-to-end acceptance. See `PHASE_0-4_REMEDIATION_STATUS.md` for current test evidence and outstanding gates.
- **NOT_STARTED**: Requirement not yet addressed
- **IN_PROGRESS**: Currently being implemented
- **IMPLEMENTED**: Code written, awaiting testing
- **IMPLEMENTED — NOT FULLY VERIFIED**: Implementation is present, but acceptance testing is incomplete
- **PARTIALLY IMPLEMENTED**: Some required behavior is present, but a documented part is missing
- **NOT IMPLEMENTED**: Requirement has no implementation in the current project
- **TESTING**: Under test
- **VERIFIED**: Tested and confirmed working
- **BLOCKED**: Cannot proceed due to dependency

## Traceability Matrix

| Req ID | Requirement Description | Phase | Implementation Location | Test Case ID | Status |
|--------|------------------------|-------|------------------------|--------------|--------|
| **Authentication & User Management** |
| FR-AUTH-01 | User registration with email/password | 3 | `backend/app/auth/register.py`, `apps/web/src/App.tsx` | TC-AUTH-01 | VERIFIED |
| FR-AUTH-02 | User login/logout with JWT tokens | 3 | `backend/app/auth/login.py`, `apps/web/src/App.tsx` | TC-AUTH-02 | VERIFIED |
| FR-AUTH-03 | Password reset via email | 3 | `backend/app/auth/reset.py` | TC-AUTH-03 | IMPLEMENTED |
| FR-AUTH-04 | Optional Google OAuth sign-in | 3 | `backend/app/auth/oauth.py`, Supabase config | TC-AUTH-04 | IMPLEMENTED |
| FR-AUTH-05 | Secure session management with token refresh | 3 | `backend/app/auth/session.py`, `backend/app/auth/verify_token.py` | TC-AUTH-05 | VERIFIED |
| FR-AUTH-06 | User profile management | 3 | `backend/app/user/profile.py` | TC-AUTH-06 | VERIFIED |
| FR-AUTH-07 | User data export (GDPR) | 12 | `backend/user/export.py` | TC-AUTH-07 | NOT_STARTED |
| FR-AUTH-08 | User account deletion workflow | 12 | `backend/user/delete.py` | TC-AUTH-08 | NOT_STARTED |
| **Accounts & Payment Methods** |
| FR-ACC-01 | Create/edit/archive financial accounts | 4 | `backend/app/transactions/router.py` | TC-ACC-01 | VERIFIED |
| FR-ACC-02 | Archive without losing history | 4 | `backend/app/transactions/crud.py` | TC-ACC-02 | VERIFIED |
| FR-ACC-03 | Payment method labels | 4 | `backend/app/transactions/schemas.py` | TC-ACC-03 | VERIFIED |
| FR-ACC-04 | No storage of payment secrets | 4 | Code review, security audit | TC-SEC-01 | VERIFIED |
| **Transactions** |
| FR-TXN-01 | Create income transactions | 4 | `backend/app/transactions/crud.py`, `backend/app/transactions/router.py` | TC-TXN-01 | VERIFIED |
| FR-TXN-02 | Create expense transactions | 4 | `backend/app/transactions/crud.py`, `backend/app/transactions/router.py` | TC-TXN-02 | VERIFIED |
| FR-TXN-03 | Create transfer transactions | 4 | `backend/app/transactions/crud.py`, `backend/app/transactions/router.py` | TC-TXN-03 | VERIFIED |
| FR-TXN-04 | Create refund transactions | 4 | `backend/app/transactions/crud.py`, `backend/app/transactions/router.py` | TC-TXN-04 | VERIFIED |
| FR-TXN-05 | View transaction list with pagination | 4 | `backend/app/transactions/crud.py`, `backend/app/transactions/router.py` | TC-TXN-05, TC-TXN-08 | VERIFIED |
| FR-TXN-06 | Search by description/merchant | 4 | `backend/app/transactions/crud.py` | TC-TXN-06 | VERIFIED |
| FR-TXN-07 | Filter by date, category, account, type, amount | 4 | `backend/app/transactions/crud.py`, `backend/app/transactions/router.py` | TC-TXN-07 | VERIFIED |
| FR-TXN-08 | Sort by date, amount, category | 4 | `backend/app/transactions/crud.py` | TC-TXN-05 | VERIFIED |
| FR-TXN-09 | Edit transactions | 4 | `backend/app/transactions/crud.py`, `backend/app/transactions/router.py` | TC-TXN-09 | VERIFIED |
| FR-TXN-10 | Delete with confirmation | 4 | `backend/app/transactions/crud.py`, `backend/app/transactions/router.py` | TC-TXN-10 | VERIFIED |
| FR-TXN-11 | Transaction fields complete | 4 | `backend/app/transactions/schemas.py`, `backend/app/transactions/crud.py` | TC-TXN-11 | VERIFIED |
| FR-TXN-12 | Decimal-safe money handling | 4 | `backend/app/transactions/crud.py`, `backend/app/utils/money.py` | TC-TXN-12 | VERIFIED |
| FR-TXN-13 | Validation: required, positive, valid dates, currencies | 4 | `backend/app/transactions/validation.py` | TC-TXN-13 | VERIFIED |
| FR-TXN-14 | Transfers not counted as income/expense | 4 | `backend/app/transactions/crud.py` (transfer type tracked) | TC-TXN-14 | VERIFIED |
| FR-TXN-15 | Refunds adjust category totals | 4 | `backend/app/reports/category_totals.py` | TC-TXN-15 | VERIFIED |
| **Categories** |
| FR-CAT-01 | Default starter categories | 4 | `backend/app/categories/defaults.py` | TC-CAT-01 | VERIFIED |
| FR-CAT-02 | Custom categories and subcategories | 4 | `backend/app/categories/crud.py` | TC-CAT-02 | VERIFIED |
| FR-CAT-03 | User override ML suggestions | 8 | `frontend/transactions/CategorySuggestion.tsx` | TC-CAT-03 | NOT_STARTED |
| FR-CAT-04 | Category CRUD operations | 4 | `backend/app/categories/crud.py` | TC-CAT-04 | VERIFIED |
| **Dashboard** |
| FR-DASH-01 | Period income/expense/net cash flow | 5 | `apps/web/src/App.tsx` (period summaries) | TC-DASH-01 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-DASH-02 | Budget position overview | 5 | `apps/web/src/App.tsx` (`DashboardInsights` budget health) | TC-DASH-02 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-DASH-03 | Recent transactions list | 5 | `apps/web/src/App.tsx` (`TransactionTable` recent list) | TC-DASH-03 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-DASH-04 | Category distribution chart | 5 | `apps/web/src/App.tsx` (`DashboardInsights` category donut) | TC-DASH-04 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-DASH-05 | Income vs expense trend chart | 5 | `apps/web/src/App.tsx` (`TrendChart`) | TC-DASH-05 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-DASH-06 | Date range selector | 5 | `apps/web/src/App.tsx` (`dashboardPeriod` selector; preset periods only) | TC-DASH-06 | PARTIALLY IMPLEMENTED |
| FR-DASH-07 | Clear definitions and empty states | 5 | `apps/web/src/App.tsx` (`Empty`, dashboard empty states) | TC-DASH-07 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-DASH-08 | Responsive layout | 5 | `apps/web/src/index.css` (responsive dashboard rules) | TC-DASH-08 | IMPLEMENTED — NOT FULLY VERIFIED |
| **Budget Management** |
| FR-BUD-01 | Overall budget for period | 5 | `backend/app/financial_modules.py`; `apps/web/src/App.tsx` | TC-BUD-01 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-BUD-02 | Category-specific budgets | 5 | `backend/app/financial_modules.py`; `apps/web/src/App.tsx` category budget form | TC-BUD-02 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-BUD-03 | Spent, remaining, percentage calculations | 5 | `backend/app/financial_modules.py` (`_budget_spent`, `list_budgets`) | TC-BUD-03 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-BUD-04 | Configurable warning thresholds | 5 | `backend/app/financial_modules.py`; `apps/web/src/App.tsx` configurable thresholds | TC-BUD-04 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-BUD-05 | Pace-of-spending warnings | 5 | No pace-of-spending projection or warning implementation found | TC-BUD-05 | NOT IMPLEMENTED |
| FR-BUD-06 | Budget progress visualization | 5 | `apps/web/src/App.tsx` (`DashboardInsights` and budget list progress bars) | TC-BUD-06 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-BUD-07 | Budget vs actual comparison | 6 | `backend/reports/budget_vs_actual.py` | TC-BUD-07 | NOT_STARTED |
| **Savings Goals** |
| FR-GOAL-01 | Create goal with title, target, date | 5 | `backend/app/financial_modules.py`; `apps/web/src/App.tsx` goal form | TC-GOAL-01 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-GOAL-02 | Track current amount | 5 | `backend/app/financial_modules.py`; `apps/web/src/App.tsx` goal progress | TC-GOAL-02 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-GOAL-03 | Required periodic contribution | 5 | `backend/app/financial_modules.py` (`required_monthly_contribution`) | TC-GOAL-03 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-GOAL-04 | Progress visualization | 5 | `apps/web/src/App.tsx` (goal progress summary/progress display) | TC-GOAL-04 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-GOAL-05 | What-if simulation | 12 | `backend/goals/simulation.py`, `frontend/goals/WhatIfSimulator.tsx` | TC-GOAL-05 | NOT_STARTED |
| **Analytics & Reports** |
| FR-RPT-01 | Period-over-period comparisons | 6 | `backend/reports/comparison.py` | TC-RPT-01 | NOT_STARTED |
| FR-RPT-02 | Category spending trends | 6 | `backend/reports/category_trends.py` | TC-RPT-02 | NOT_STARTED |
| FR-RPT-03 | Top merchants by spend | 6 | `backend/reports/top_merchants.py` | TC-RPT-03 | NOT_STARTED |
| FR-RPT-04 | Monthly summary report | 6 | `backend/reports/monthly_summary.py`, `frontend/reports/MonthlyReport.tsx` | TC-RPT-04 | NOT_STARTED |
| FR-RPT-05 | CSV export transactions | 6 | `backend/export/transactions_csv.py` | TC-RPT-05 | NOT_STARTED |
| FR-RPT-06 | CSV export reports | 6 | `backend/export/reports_csv.py` | TC-RPT-06 | NOT_STARTED |
| FR-RPT-07 | PDF export reports | 12 | `backend/export/reports_pdf.py` | TC-RPT-07 | NOT_STARTED |
| FR-RPT-08 | Chart totals traceable to transactions | 6 | `backend/reports/traceability.py`, test verification | TC-RPT-08 | NOT_STARTED |
| **Recurring Payments** |
| FR-REC-01 | Detect recurring patterns | 6 | `backend/recurring/detector.py` | TC-REC-01 | NOT_STARTED |
| FR-REC-02 | User confirm/edit/dismiss | 6 | `backend/recurring/confirm.py`, `frontend/recurring/RecurringManager.tsx` | TC-REC-02 | NOT_STARTED |
| FR-REC-03 | Expected date and cost display | 6 | `frontend/recurring/UpcomingRecurring.tsx` | TC-REC-03 | NOT_STARTED |
| FR-REC-04 | Upcoming payment notifications | 12 | `backend/notifications/recurring.py` | TC-REC-04 | NOT_STARTED |
| **Notifications** |
| FR-NOTIF-01 | Budget alerts | 12 | `backend/notifications/budget_alerts.py` | TC-NOTIF-01 | NOT_STARTED |
| FR-NOTIF-02 | Recurring payment reminders | 12 | `backend/notifications/recurring_reminders.py` | TC-NOTIF-02 | NOT_STARTED |
| FR-NOTIF-03 | Goal milestones | 12 | `backend/notifications/goal_milestones.py` | TC-NOTIF-03 | NOT_STARTED |
| FR-NOTIF-04 | In-app first, email/push later | 12 | `backend/notifications/delivery.py` | TC-NOTIF-04 | NOT_STARTED |
| FR-NOTIF-05 | User-controlled frequency, privacy text | 12 | `frontend/settings/NotificationSettings.tsx` | TC-NOTIF-05 | NOT_STARTED |
| **Statement Import** |
| FR-IMP-01 | CSV import template | 6 | `docs/csv_template.md`, `backend/import/template.py` | TC-IMP-01 | NOT_STARTED |
| FR-IMP-02 | Preview parsed rows | 6 | `backend/import/preview.py`, `frontend/import/ImportPreview.tsx` | TC-IMP-02 | NOT_STARTED |
| FR-IMP-03 | Column mapping interface | 6 | `frontend/import/ColumnMapper.tsx` | TC-IMP-03 | NOT_STARTED |
| FR-IMP-04 | Duplicate detection and review | 6 | `backend/import/duplicates.py` | TC-IMP-04 | NOT_STARTED |
| FR-IMP-05 | User confirmation before import | 6 | `frontend/import/ImportConfirm.tsx` | TC-IMP-05 | NOT_STARTED |
| FR-IMP-06 | PDF/bank format parsing | 12 | `backend/import/pdf_parser.py` | TC-IMP-06 | NOT_STARTED |
| **Receipt Scanner / OCR** |
| FR-OCR-01 | Receipt upload/camera capture | 11 | `frontend/ocr/ReceiptUpload.tsx`, mobile camera | TC-OCR-01 | NOT_STARTED |
| FR-OCR-02 | File type/size validation | 11 | `backend/ocr/validation.py` | TC-OCR-02 | NOT_STARTED |
| FR-OCR-03 | Image preprocessing with OpenCV | 11 | `backend/ocr/preprocessing.py` | TC-OCR-03 | NOT_STARTED |
| FR-OCR-04 | OCR integration evaluation | 11 | `backend/ocr/engine.py`, evaluation notebook | TC-OCR-04 | NOT_STARTED |
| FR-OCR-05 | Extract merchant, date, total, tax, items | 11 | `backend/ocr/extraction.py` | TC-OCR-05 | NOT_STARTED |
| FR-OCR-06 | ML categorization suggestion | 11 | `backend/ml/categorization/predict.py` | TC-OCR-06 | NOT_STARTED |
| FR-OCR-07 | Editable draft, confirmation required | 11 | `frontend/ocr/OCRDraft.tsx` | TC-OCR-07 | NOT_STARTED |
| FR-OCR-08 | Private image storage, confidence tracking | 11 | Supabase storage, `backend/ocr/storage.py` | TC-OCR-08 | NOT_STARTED |
| FR-OCR-09 | Field-level OCR accuracy measurement | 11 | Evaluation notebook, `docs/ocr_accuracy.md` | TC-OCR-09 | NOT_STARTED |
| **ML: Transaction Categorization** |
| FR-ML-CAT-01 | Define categories, prepare labeled dataset | 8 | `ml/categorization/dataset_prep.ipynb` | TC-ML-CAT-01 | NOT_STARTED |
| FR-ML-CAT-02 | Document dataset source/permissions | 8 | `ml/categorization/DATASET.md` | TC-ML-CAT-02 | NOT_STARTED |
| FR-ML-CAT-03 | Clean descriptions, preprocess text | 8 | `ml/categorization/preprocessing.py` | TC-ML-CAT-03 | NOT_STARTED |
| FR-ML-CAT-04 | Train/validation/test split | 8 | `ml/categorization/split.py` | TC-ML-CAT-04 | NOT_STARTED |
| FR-ML-CAT-05 | TF-IDF + Logistic Regression baseline | 8 | `ml/categorization/train_baseline.py` | TC-ML-CAT-05 | NOT_STARTED |
| FR-ML-CAT-06 | Compare alternative classifier | 8 | `ml/categorization/compare_models.py` | TC-ML-CAT-06 | NOT_STARTED |
| FR-ML-CAT-07 | Evaluate macro-F1, precision/recall, confusion matrix | 8 | `ml/categorization/evaluate.py` | TC-ML-CAT-07 | NOT_STARTED |
| FR-ML-CAT-08 | Save pipeline + model + metadata | 8 | `ml/categorization/save_pipeline.py` | TC-ML-CAT-08 | NOT_STARTED |
| FR-ML-CAT-09 | FastAPI prediction endpoint with confidence | 8 | `backend/ml/categorization/predict_endpoint.py` | TC-ML-CAT-09 | NOT_STARTED |
| FR-ML-CAT-10 | User corrections with consent | 8 | `backend/ml/categorization/feedback.py` | TC-ML-CAT-10 | NOT_STARTED |
| FR-ML-CAT-11 | Low confidence asks confirmation | 8 | `frontend/transactions/CategorySuggestion.tsx` | TC-ML-CAT-11 | NOT_STARTED |
| FR-ML-CAT-12 | No silent retraining from edits | 8 | Process documentation, code review | TC-ML-CAT-12 | NOT_STARTED |
| **ML: Forecasting** |
| FR-ML-FCST-01 | Daily/weekly/monthly spending features | 9 | `ml/forecasting/features.py` | TC-ML-FCST-01 | IMPLEMENTED — synthetic/local validation only where applicable |
| FR-ML-FCST-02 | Simple forecast baseline | 9 | `ml/forecasting/baseline.py` | TC-ML-FCST-02 | IMPLEMENTED — synthetic/local validation only where applicable |
| FR-ML-FCST-03 | Compare regression/time-series approaches | 9 | `ml/forecasting/compare_models.py` | TC-ML-FCST-03 | PARTIAL — offline synthetic benchmark; live real-user validation pending |
| FR-ML-FCST-04 | Chronological validation (no time leakage) | 9 | `ml/forecasting/validation.py` | TC-ML-FCST-04 | IMPLEMENTED — synthetic/local validation only where applicable |
| FR-ML-FCST-05 | MAE/RMSE, minimum history requirements | 9 | `ml/forecasting/evaluate.py` | TC-ML-FCST-05 | IMPLEMENTED — synthetic/local validation only where applicable |
| FR-ML-FCST-06 | Forecasts as estimates with confidence | 9 | `backend/ml/forecasting/predict.py`, `frontend/forecast/ForecastChart.tsx` | TC-ML-FCST-06 | PARTIAL — offline synthetic benchmark; live real-user validation pending |
| FR-ML-FCST-07 | Insufficient history = unavailable state | 9 | `backend/ml/forecasting/check_history.py` | TC-ML-FCST-07 | IMPLEMENTED — synthetic/local validation only where applicable |
| **ML: Anomaly Detection** |
| FR-ML-ANOM-01 | Rule-based anomaly flags | 9 | `ml/anomaly/rules.py` | TC-ML-ANOM-01 | IMPLEMENTED — synthetic/local validation only where applicable |
| FR-ML-ANOM-02 | Compare Isolation Forest or LOF | 9 | `ml/anomaly/compare_models.py` | TC-ML-ANOM-02 | PARTIAL — offline synthetic benchmark; live real-user validation pending |
| FR-ML-ANOM-03 | Review false positives, tune thresholds | 9 | `ml/anomaly/tune_thresholds.py` | TC-ML-ANOM-03 | PARTIAL — offline synthetic benchmark; live real-user validation pending |
| FR-ML-ANOM-04 | Explain alerts using history comparisons | 9 | `backend/ml/anomaly/explain.py` | TC-ML-ANOM-04 | IMPLEMENTED — synthetic/local validation only where applicable |
| FR-ML-ANOM-05 | Anomaly flags as review prompts, not fraud | 9 | `frontend/anomaly/AnomalyReview.tsx` | TC-ML-ANOM-05 | IMPLEMENTED — synthetic/local validation only where applicable |
| **AI Assistant** |
| FR-AI-01 | Define supported questions, data permissions | 10 | `backend/ai/permissions.py`, `docs/ai_supported_questions.md` | TC-AI-01 | NOT_STARTED |
| FR-AI-02 | Backend functions: totals, comparisons, trends | 10 | `backend/ai/calculations.py` | TC-AI-02 | NOT_STARTED |
| FR-AI-03 | LLM integration through backend only | 10 | `backend/ai/llm_client.py` | TC-AI-03 | NOT_STARTED |
| FR-AI-04 | Pass verified calculations to LLM | 10 | `backend/ai/assistant.py` | TC-AI-04 | NOT_STARTED |
| FR-AI-05 | State date range and evidence | 10 | `backend/ai/response_formatter.py` | TC-AI-05 | NOT_STARTED |
| FR-AI-06 | Label estimates and limitations | 10 | `frontend/ai/ChatInterface.tsx` | TC-AI-06 | NOT_STARTED |
| FR-AI-07 | Test prompt injection, cross-user boundaries | 10 | Security test suite | TC-AI-07 | NOT_STARTED |
| FR-AI-08 | Chat UI and insight cards | 10 | `frontend/ai/ChatInterface.tsx`, `frontend/ai/InsightCards.tsx` | TC-AI-08 | NOT_STARTED |
| FR-AI-09 | Deterministic recommendation rules | 10 | `backend/ai/recommendations.py` | TC-AI-09 | NOT_STARTED |
| FR-AI-10 | Core app works when LLM down | 10 | `backend/ai/fallback.py`, integration tests | TC-AI-10 | NOT_STARTED |
| **Mobile-Specific Features** |
| FR-MOB-01 | React Native + Expo + TypeScript app | 7 | `apps/mobile/` | TC-MOB-01 | IMPLEMENTED (runtime check pending) |
| FR-MOB-02 | Sign-in, secure session handling | 7 | `apps/mobile/src/api.ts` (Supabase + SecureStore) | TC-MOB-02 | IMPLEMENTED (live auth test pending) |
| FR-MOB-03 | Connect to FastAPI endpoints | 7 | `apps/mobile/src/api.ts` | TC-MOB-03 | IMPLEMENTED (live API test pending) |
| FR-MOB-04 | Mobile home, quick-add expense | 7 | `apps/mobile/src/App.tsx` | TC-MOB-04 | IMPLEMENTED (device test pending) |
| FR-MOB-05 | Recent categories, date/amount input, validation | 7 | `apps/mobile/src/App.tsx` | TC-MOB-05 | IMPLEMENTED (device test pending) |
| FR-MOB-06 | Transaction history, budget progress | 7 | `apps/mobile/src/App.tsx` | TC-MOB-06 | IMPLEMENTED (live API test pending) |
| FR-MOB-07 | Camera/receipt upload entry | 7 | `apps/mobile/src/App.tsx`, `apps/mobile/src/api.ts` | TC-MOB-07 | IMPLEMENTED (device/storage test pending) |
| FR-MOB-08 | Android permissions, network failure, small screens | 7 | `apps/mobile/src/App.tsx`, `PHASE_7_IMPLEMENTATION_REPORT.md` | TC-MOB-08 | PARTIALLY_IMPLEMENTED (physical-device test pending) |
| FR-MOB-09 | Shared web/mobile data (same backend) | 7 | `apps/mobile/src/api.ts` uses existing FastAPI routes | TC-MOB-09 | IMPLEMENTED (cross-client acceptance test pending) |
| FR-MOB-10 | Push notifications | — | Removed by product decision (2027-01-02) | — | REMOVED |
| FR-MOB-11 | Speech-to-text expense draft | 11 | `mobile/components/VoiceInput.tsx` | TC-MOB-11 | NOT_STARTED |
| FR-MOB-12 | Offline drafts | 12 | `mobile/storage/offline.ts` | TC-MOB-12 | NOT_STARTED |
| **Advanced Features** |
| FR-ADV-01 | Financial health indicator | 12 | `backend/advanced/health_indicator.py` | TC-ADV-01 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-ADV-02 | Scenario simulator | 12 | `backend/advanced/simulator.py`, `frontend/advanced/Simulator.tsx` | TC-ADV-02 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-ADV-03 | Spending clustering | 12 | `ml/advanced/clustering.py` | TC-ADV-03 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-ADV-04 | Shared expenses | 12 | `backend/advanced/shared_expenses.py` | TC-ADV-04 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-ADV-05 | Multi-currency support | 12 | `backend/advanced/currency.py` | TC-ADV-05 | IMPLEMENTED — NOT FULLY VERIFIED |
| FR-ADV-06 | In-app and email alerts (push removed) | 12 | backend financial notification modules | TC-ADV-06 | IN-APP IMPLEMENTED; EMAIL CONFIGURATION PENDING |
| FR-ADV-07 | ML explainability (SHAP) | 12 | `ml/advanced/explainability.py` | TC-ADV-07 | PARTIALLY IMPLEMENTED |
| **Non-Functional: Security** |
| NFR-SEC-01 | HTTPS enforced | 2/13 | Infrastructure config, CI/CD | TC-SEC-01 | NOT_STARTED |
| NFR-SEC-02 | Env vars for secrets, no commit | 2 | `.env.example`, `.gitignore`, pre-commit hooks | TC-SEC-02 | NOT_STARTED |
| NFR-SEC-03 | Backend token verification | 3 | `backend/app/auth/verify_token.py` | TC-SEC-03 | VERIFIED |
| NFR-SEC-04 | RLS on all user-owned tables | 3 | Supabase migrations, `supabase/migrations/` | TC-SEC-04 | VERIFIED |
| NFR-SEC-05 | RLS tested with multiple users | 3 | `backend/tests/test_rls_cross_user.py`, `storage_rls_test.py` | TC-SEC-05 | VERIFIED |
| NFR-SEC-06 | File upload validation | 11 | `backend/ocr/validation.py` | TC-SEC-06 | NOT_STARTED |
| NFR-SEC-07 | No payment secrets storage | 4 | Code review, security audit | TC-SEC-07 | NOT_STARTED |
| NFR-SEC-08 | Rate limiting sensitive endpoints | 13 | `backend/app/core/operations.py`, `backend/app/main.py` (Redis/Lua shared limiter; live Redis test pending) | TC-SEC-08 | IMPLEMENTED — NOT FULLY VERIFIED |
| NFR-SEC-09 | AI protected from prompt injection | 10 | `backend/ai/prompt_injection_test.py` | TC-SEC-09 | NOT_STARTED |
| NFR-SEC-10 | Sensitive data out of logs | 2/13 | `backend/app/core/operations.py`; request metadata-only logging and query-string privacy test | TC-SEC-10 | IMPLEMENTED — NOT FULLY VERIFIED |
| NFR-SEC-11 | Data export/deletion workflows | 12 | `backend/user/export.py`, `backend/user/delete.py` | TC-SEC-11 | NOT_STARTED |
| **Non-Functional: Performance** |
| NFR-PERF-01 | API < 200ms simple queries | 13 | `scripts/load_test.py`; P50/P90/P95/P99 measurement tool, target latency not measured | TC-PERF-01 | PARTIALLY IMPLEMENTED |
| NFR-PERF-02 | API < 500ms complex queries | 13 | Load testing | TC-PERF-02 | NOT_STARTED |
| NFR-PERF-03 | Dashboard < 2s load | 13 | Frontend performance testing | TC-PERF-03 | NOT_STARTED |
| NFR-PERF-04 | Mobile entry < 1s | 13 | Mobile performance testing | TC-PERF-04 | NOT_STARTED |
| NFR-PERF-05 | DB queries optimized with indexes | 3/13 | Migration indexes, query analysis | TC-PERF-05 | NOT_STARTED |
| NFR-PERF-06 | Pagination for all lists | 4 | `backend/utils/pagination.py` | TC-PERF-06 | NOT_STARTED |
| **Non-Functional: Reliability** |
| NFR-REL-01 | 99.9% uptime | 13 | Infrastructure SLA, monitoring | TC-REL-01 | NOT_STARTED |
| NFR-REL-02 | Automated DB backups | 13 | encrypted backup/restore scripts and `.github/workflows/database-backup.yml`; provider secrets and live restore pending | TC-REL-02 | PARTIALLY IMPLEMENTED |
| NFR-REL-03 | Health check endpoints | 2/13 | `backend/app/main.py` (/health, /health/ready), `backend/tests/test_phase13_operations.py` | TC-REL-03 | VERIFIED |
| NFR-REL-04 | Error monitoring and alerting | 13 | `backend/app/main.py` optional Sentry + structured request logs; DSN/alert delivery remain owner-configured | TC-REL-04 | PARTIALLY IMPLEMENTED |
| NFR-REL-05 | Core works when AI/ML down | 10 | Integration tests with ML mocked down | TC-REL-05 | NOT_STARTED |
| NFR-REL-06 | Graceful ML degradation | 8-11 | Frontend error boundaries for ML | TC-REL-06 | NOT_STARTED |
| **Non-Functional: Usability** |
| NFR-USE-01 | Responsive design | 1/5 | Tailwind breakpoints, mobile testing | TC-USE-01 | NOT_STARTED |
| NFR-USE-02 | WCAG AA contrast | 1 | Design system, axe-core testing | TC-USE-02 | NOT_STARTED |
| NFR-USE-03 | Loading/empty/success/error states | 4-6 | Component library, storybook | TC-USE-03 | NOT_STARTED |
| NFR-USE-04 | Helpful error messages | 2 | `backend/utils/errors.py`, frontend error display | TC-USE-04 | NOT_STARTED |
| NFR-USE-05 | Smooth interactions, subtle animations | 1 | Framer Motion / CSS transitions | TC-USE-05 | NOT_STARTED |
| NFR-USE-06 | Professional fintech appearance | 1 | Figma design system, visual review | TC-USE-06 | NOT_STARTED |
| **Non-Functional: Maintainability** |
| NFR-MAINT-01 | Clean modular architecture | 2 | Project structure, code review | TC-MAINT-01 | NOT_STARTED |
| NFR-MAINT-02 | TypeScript strict mode | 2 | `tsconfig.json` strict: true | TC-MAINT-02 | NOT_STARTED |
| NFR-MAINT-03 | OpenAPI documentation | 13 | `backend/openapi.yaml`, auto-generated | TC-MAINT-03 | NOT_STARTED |
| NFR-MAINT-04 | DB migrations for all changes | 3 | Supabase migrations, version control | TC-MAINT-04 | NOT_STARTED |
| NFR-MAINT-05 | Centralized error handling | 2 | `backend/middleware/error_handler.py` | TC-MAINT-05 | NOT_STARTED |
| NFR-MAINT-06 | Consistent naming conventions | 2 | ESLint, Prettier, style guide | TC-MAINT-06 | NOT_STARTED |
| NFR-MAINT-07 | Input validation at API boundaries | 2 | Pydantic models, validation middleware | TC-MAINT-07 | NOT_STARTED |
| **Non-Functional: Scalability** |
| NFR-SCALE-01 | Horizontal scaling backend | 13 | Docker, Render config | TC-SCALE-01 | NOT_STARTED |
| NFR-SCALE-02 | DB connection pooling | 3 | Supabase pooler, SQLAlchemy pool | TC-SCALE-02 | NOT_STARTED |
| NFR-SCALE-03 | Caching strategy | 13 | Redis/cache layer for frequent queries | TC-SCALE-03 | NOT_STARTED |
| **Non-Functional: Testing** |
| NFR-TEST-01 | Unit tests financial calculations | 4 | `tests/unit/calculations_test.py` | TC-TEST-01 | NOT_STARTED |
| NFR-TEST-02 | API tests auth, validation, CRUD | 3-6 | `tests/api/` | TC-TEST-02 | NOT_STARTED |
| NFR-TEST-03 | RLS tests cross-user isolation | 3 | `backend/tests/test_rls_cross_user.py`, `storage_rls_test.py` | TC-TEST-03 | VERIFIED |
| NFR-TEST-04 | Frontend tests forms, filters, charts | 5-6 | `frontend/tests/` (Vitest/React Testing Library) | TC-TEST-04 | NOT_STARTED |
| NFR-TEST-05 | Mobile tests quick entry, camera | 7 | `mobile/tests/` (Detox/Jest) | TC-TEST-05 | NOT_STARTED |
| NFR-TEST-06 | Import tests valid, invalid, duplicate | 6 | `tests/import/` | TC-TEST-06 | NOT_STARTED |
| NFR-TEST-07 | ML metrics evaluation | 8-11 | `ml/*/evaluate.py`, notebooks | TC-TEST-07 | NOT_STARTED |
| NFR-TEST-08 | Regression testing each phase | 2-14 | `.github/workflows/ci.yml`; CI execution on GitHub release branch pending | TC-TEST-08 | IMPLEMENTED — NOT FULLY VERIFIED |

## Phase Summary

| Phase | Requirements Count | NOT_STARTED | IN_PROGRESS | IMPLEMENTED | TESTING | VERIFIED | BLOCKED |
|-------|-------------------|-------------|-------------|-------------|---------|----------|---------|
| 0 | 0 (Planning) | 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 4 (UI/UX NFR) | 4 | 0 | 0 | 0 | 0 | 0 |
| 2 | 11 (Foundation + NFR) | 11 | 0 | 0 | 0 | 0 | 0 |
| 3 | 14 (Auth + DB + Security NFR) | 5 | 0 | 2 | 0 | 7 | 0 |
| 4 | 26 (Core Financial) | 4 | 0 | 0 | 0 | 22 | 0 |
| 5 | 19 | 19 | 0 | 0 | 0 | 0 | 0 |
| 6 | 17 | 17 | 0 | 0 | 0 | 0 | 0 |
| 7 | 10 | 10 | 0 | 0 | 0 | 0 | 0 |
| 8 | 15 | 15 | 0 | 0 | 0 | 0 | 0 |
| 9 | 12 | 12 | 0 | 0 | 0 | 0 | 0 |
| 10 | 12 | 12 | 0 | 0 | 0 | 0 | 0 |
| 11 | 11 | 11 | 0 | 0 | 0 | 0 | 0 |
| 12 | 21 | 21 | 0 | 0 | 0 | 0 | 0 |
| 13 | 11 | 11 | 0 | 0 | 0 | 0 | 0 |
| 14 | 0 (supporting phase only) | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **183** | **153** | **0** | **2** | **0** | **30** | **0** |

## Notes
- Phase totals use the primary-phase counting rule above; secondary phase references are supporting scope only
- This matrix will be updated as each phase is completed
- Status changes require corresponding test execution and verification
- No requirement should be marked VERIFIED without passing tests
- Blocked items must have a clear resolution path documented


## Phase 6 implementation addendum (2026-12-23)

| Requirement | Implementation | Status |
|---|---|---|
| FR-RPT-P6-01 Date-bounded financial summary | `GET /phase6/reports/summary` | Implemented; live reconciliation pending |
| FR-IMP-P6-01 CSV transaction import | `POST /phase6/transactions/import` with ownership checks, validation and duplicate skipping | Implemented; live import test pending |
| FR-EXP-P6-01 CSV transaction export | `GET /phase6/transactions/export.csv` | Implemented; live export test pending |
| FR-EXP-P6-02 PDF report output | Browser print / Save as PDF | Implemented via browser |
| FR-REC-P6-01 Recurring schedule management | Existing recurring-payment CRUD and pause/resume UI | Existing implementation reused |
| FR-NOT-P6-01 Due/upcoming reminders | Existing notification generation and inbox | Existing implementation reused |
| FR-INS-P6-01 Descriptive spending trends | Monthly/category report summaries | Implemented; no ML forecasting claimed |

Acceptance remains pending target-environment automated tests, live Supabase persistence and cross-user isolation verification.


### Phase 13 evidence note

Phase 13 implementation and verification evidence are recorded in `PHASE_13_IMPLEMENTATION_REPORT.md`, `PHASE_13_OPERATIONS_GUIDE.md` and `PHASE_13_RELEASE_RUNBOOK.md`. NFR-REL-03 is VERIFIED from local endpoint tests. Rate limiting, log privacy, performance probes, backup automation and monitoring foundations are implemented but remain NOT FULLY VERIFIED until live infrastructure evidence is collected. Backend coverage is currently 62%, below the >80% target; web/mobile CI and production release gates remain outstanding. A deployment manifest is not equivalent to a deployed service.
