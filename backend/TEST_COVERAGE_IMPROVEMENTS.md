# Backend Test Coverage Improvements

This update adds `tests/test_backend_coverage_expansion.py` with deterministic unit/regression tests using an in-memory Supabase-compatible fake. The tests do not contact or modify a real Supabase project.

## Added coverage areas

- Transaction input validation, output mapping, expense creation, transfer creation, transfer currency validation, list filtering, balances, and refund deletion protection.
- Phase 11 voice parsing, duplicate detection, receipt ownership checks, successful receipt parsing/persistence, and unreadable receipt handling.
- Advanced financial scenario calculations, identity currency conversion, provider failure handling, financial-health insufficient/mixed-currency handling, shared-expense split validation, ML explanation reconciliation, and insufficient clustering data.
- Financial-module budget creation/listing/updating, date/threshold validation, refund-aware budget spending, goal creation/contributions/progress, recurring payments, receipt ownership/update, and idempotent notification generation.
- Password hashing/verification, token issue/decode/rejection, and production secret validation.
- Category report totals including refund netting and uncategorized expenses.

## Verification performed for this archive

Command:

```powershell
python -m pytest tests/ -q --cov=app --cov-report=term-missing --cov-report=html
```

Result in the implementation environment: **79 passed, 10 skipped, 0 failed; 77% statement coverage**.

The implementation environment used Python 3.13.5 on Linux. The project owner should rerun the command in their Windows/Python 3.12 virtual environment; exact coverage can vary slightly by interpreter and dependency versions.

The 10 existing legacy SQLite/local-JWT tests remain skipped. They were not silently re-enabled because they target the retired authentication/database path; their relevant behaviours need current Supabase-backed integration coverage.
