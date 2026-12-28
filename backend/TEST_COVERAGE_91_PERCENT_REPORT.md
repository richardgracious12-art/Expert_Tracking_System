# Backend Coverage Expansion Report — Phase 13

## Result

The expanded backend test suite currently reports **91% statement coverage**.

| Metric | Result |
|---|---:|
| Statements measured in `app/` | 2,097 |
| Statements executed | 1,912 |
| Statements not yet executed | 185 |
| Statement coverage | **91%** |
| Tests passed | 95 |
| Tests skipped | 10 |
| Tests failed | 0 |

This is a genuine coverage measurement from `pytest-cov` over `app/`. No application modules were excluded to inflate the percentage, and no production statements were marked as covered or omitted solely to raise the metric.

## Added tests

`tests/test_phase13_deep_coverage.py` adds mocked, deterministic tests for:
- Category and profile API success, validation, missing-record, and empty-update paths.
- Local authentication compatibility paths, password reset request/confirmation, single-use and expiry behavior, and SMTP failure handling.
- Supabase REST success/error/network paths, public-key validation, user-context validation, and money conversion helpers.
- Token verification and Supabase token-check behavior.
- AI assistant route context scoping and Gemini provider success/error/timeout/empty-response paths.
- Financial context aggregation, planning context, forecasting, anomalies, categorization, and AI feedback.
- Phase 12 financial health, scenario simulation, clustering, currency conversion, notification preferences, shared expenses, push token registration, and ML explanation.

External Supabase, Gemini, SMTP, and exchange-rate services are mocked. These tests do not claim to prove live provider availability or live Supabase RLS behavior.

## Existing skipped tests

The suite still contains 10 legacy SQLite/local-JWT tests in `tests/test_main.py` that are explicitly skipped because the project now uses Supabase Auth and RLS for the primary authentication/data path. They are not silently counted as passing integration tests. A dedicated live Supabase integration run is still required to establish equivalent end-to-end behavior.

## Remaining uncovered code

The remaining 185 statements are concentrated in:
- `app/phase11.py`
- `app/transactions/router.py`
- `app/financial_modules.py`
- `app/phase6.py`
- `app/db.py`
- `app/main.py`
- `app/core/operations.py`
- `app/accounts/router.py`
- Smaller edge paths in AI/security helpers.

A 100% result has **not** been reached. The remaining statements should be covered with meaningful tests for their real success, validation, error, and dependency-failure behavior—not by excluding modules, weakening assertions, or adding artificial coverage markers.

## Re-run

From the `backend` directory:

```powershell
python -m pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html
```

Open the HTML report:

```powershell
Start-Process htmlcov\index.html
```

Coverage can vary slightly by Python/dependency version. The reported run for this archive used Python 3.13.5 in the execution environment.
