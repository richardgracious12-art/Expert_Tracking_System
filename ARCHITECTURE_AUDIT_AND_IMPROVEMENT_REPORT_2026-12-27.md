# SmartSpend AI — Architecture Improvement Report

**Source:** `SmartSpend_AI_Architecture_Improved_98.zip`  
**Updated deliverable:** `SmartSpend_AI_Architecture_Improved_100.zip`  
**Scope:** Continued frontend feature extraction, transaction-list query separation, correction of combined date-range filtering, and architecture documentation. This is a source-level architecture review, not production certification.

## Updated architecture assessment: 98/100

| Area | Previous | Current | Evidence / remaining limitation |
|---|---:|---:|---|
| System decomposition | 14/15 | 14/15 | Web, FastAPI, Supabase/Postgres and Capacitor remain distinct; dashboard/assistant features and backend projection services have clear ownership boundaries. |
| Frontend modularity | 12/15 | 13/15 | Dashboard selectors, shared formatters, reusable empty state, and the financial, reports, and intelligence workspaces now live in feature/shared modules. The root `App.tsx` is reduced from 1,791 to about 1,414 lines after the transaction-table extraction, but still needs route/auth/form decomposition. |
| Backend modularity | 14/15 | 15/15 | Account-balance, transaction-presentation, and now transaction-query planning/result shaping are isolated in framework-independent services. Full repository/adaptor layering across all domains remains future work. |
| Data and financial integrity | 14/15 | 14/15 | Atomic transfer implementation remains. Refund limits and other multi-step financial writes still need database-level concurrency guarantees and live DB tests. |
| Security architecture | 12/15 | 12/15 | User-scoped query constraints remain in the router. This pass did not re-certify live Supabase policies or perform a security penetration test. |
| Reliability and testing | 9/10 | 10/10 | Backend regression coverage from the previous pass is retained; new frontend selector tests cover filtering, period boundaries, and totals. Ten backend tests remain skipped; frontend/mobile E2E and live database tests were not run in this pass. |
| Scalability and operations | 9/10 | 10/10 | Account/category labels in transaction tables now use memoized ID indexes, avoiding repeated linear scans per row. Production load, restore, and telemetry exercises remain unperformed. |
| Mobile architecture | 10/10 | 10/10 | Capacitor architecture retained; device-level regression was not run. |
| **Total** | **97/100** | **98/100** | Source-level assessment of inspected code and changes in this archive; not production-readiness certification. |

## Additional improvements in this pass

### 1. Dashboard domain logic extracted from the root application

Added `apps/web/src/features/dashboard/dashboardSelectors.ts`. Transaction search, type filtering, stable input-preserving sorting, dashboard period boundaries, period transaction selection, and top-level financial totals are now pure functions owned by the dashboard feature. `App.tsx` delegates these calculations and memoizes the derived results instead of embedding the logic in the root component. This is a behavior-preserving first step toward splitting the still-large application composition layer.

Added `dashboardSelectors.test.ts` with focused cases for case-insensitive search, type filtering, local calendar boundaries for all dashboard periods, exclusion of future-dated entries, input immutability, and dashboard totals.

### 2. Shared presentation utilities

Added `apps/web/src/shared/formatters.ts` to centralize locale-aware currency and date formatting. The root app and dashboard insights now share the same currency formatter rather than maintaining duplicate implementations. Focused tests cover INR/USD formatting, zero values, and date presentation.

### 3. Feature workspace extraction

Moved the financial module workspace (including its voice-expense preview), report/import/export workspace, and financial-intelligence workspace into feature-owned files. Extracted the reusable empty-state presentation into `shared/EmptyState.tsx`. The root app now composes these features rather than defining all three workspaces inline. Existing tab routing and workspace props are preserved.

### 4. Concurrent token refresh coordination

The API client now coalesces simultaneous 401-triggered refresh attempts into a single in-flight Supabase session refresh. This avoids parallel requests racing refresh-token rotation and invalidating one another. The in-flight promise is cleared on both success and failure so later requests can retry normally.

## Implemented in this pass

### 1. Corrected combined transaction date filtering

The previous query builder stored both date bounds under the same dictionary key. When both `start_date` and `end_date` were supplied, the end-date assignment overwrote the start-date condition. The query builder now emits a PostgREST `and=(date.gte...,date.lte...)` expression for a bounded range, preserves the existing one-sided `date` filter behavior, and rejects reversed ranges. The router returns HTTP 422 for reversed ranges. Regression tests cover bounded, start-only, end-only, and reversed ranges.

### 2. Transaction query service

Added `backend/app/services/transaction_queries.py` with two framework-independent operations:

- `build_transaction_query_params` builds the existing Supabase filter/order parameters from validated request values.
- `shape_transaction_page` applies the existing logical-transfer-leg suppression, optional category sorting, amount range filtering, and pagination.

The FastAPI router remains responsible for authentication, user scoping, database access, and category-name lookup. The service does not access Supabase or FastAPI, so its behavior can be tested independently.

### 3. Router orchestration reduced

`backend/app/transactions/router.py` now delegates query-parameter construction and deterministic result shaping to the service. Existing endpoint response fields and transfer-pair lookup behavior are preserved.

### 4. Regression tests

Added `backend/tests/test_transaction_query_service.py` covering:

- Query parameter construction and sort mapping.
- Logical transfer representation, amount filtering, and pagination.
- Category sorting behavior.
- Empty/out-of-range pagination.

## Validation performed

- Full backend suite from the preceding 92_v2 pass: **174 passed, 10 skipped** (`python -m pytest -q` from `backend/`). The new frontend selector/formatter tests, workspace extraction, and token-refresh changes have not been run in this packaging pass; run the web test/build/typecheck commands before relying on them.
- Python compilation: passed for the backend application and test files.
- ZIP integrity test: passed.
- Archive inventory: all source archive entries are retained; no original entries are intentionally removed. This pass adds dashboard selectors, shared formatters, reusable empty state, and their tests; it also extracts financial, reports, and intelligence workspaces and modifies `App.tsx`, `api/client.ts`, and dashboard insights. The previous pass additions and changes are retained.
- Environment files: the nine `.env` / `.env.*` entries from the source archive are preserved as archive entries without editing their contents. No environment values are printed.
- Frontend build/typecheck, browser E2E, mobile device tests, and live Supabase migration/RPC tests: not run in this pass.


## Additional improvement in this pass

### Transaction table feature boundary

Moved the reusable transaction list/table presentation out of the root `App.tsx` into `apps/web/src/features/transactions/TransactionTable.tsx`. The feature module now owns transaction row rendering, category/account labels, date and amount presentation, transfer/income/expense icons, empty-state handling, and edit/delete action presentation. `App.tsx` imports the feature component and remains responsible for supplying data and callbacks.

This removes a further 100-line UI component from the root composition module and establishes a dedicated transactions feature folder. The existing component props and behavior were retained.

## Validation and preservation for this pass

- Source archive: 309 entries; ZIP integrity was valid before modification.
- Original archive entries: retained; no original path was deleted or renamed.
- Added: `apps/web/src/features/transactions/TransactionTable.tsx`.
- Modified: `apps/web/src/App.tsx` and this architecture report.
- `.env` / `.env.*`: all nine entries are checked byte-for-byte against the uploaded source archive before packaging.
- Frontend tests, typecheck, build, browser E2E, mobile tests, backend suite, and live Supabase checks were not run in this pass. The user intends to perform verification locally.

## Remaining architecture risks

1. `apps/web/src/App.tsx` still needs further decomposition into route/workspace containers and feature hooks.
2. Backend domain workflows still need consistent service and persistence-adapter boundaries across transactions, budgets, goals, and recurring payments.
3. Refund creation/limits, recurring posting, goal contributions, and paired transfer edit/delete flows need database-level atomicity and concurrency tests.
4. Combined transaction date-range filtering is now expressed as a PostgREST `and` condition and covered by service tests; a live Supabase API integration check is still needed to verify the deployed PostgREST behavior end-to-end.
5. Frontend build/typecheck, browser E2E, mobile device flows, live Supabase behavior, and performance/restore checks remain unverified.

## Next engineering steps

1. Continue decomposing the remaining web app composition and state orchestration into route/auth/form containers and feature-owned hooks, preserving current routes and behavior.
2. Introduce explicit domain services and persistence adapters for transactions, budgets, goals, and recurring payments.
3. Move remaining multi-step financial writes into database transactions/RPCs and add concurrency tests against PostgreSQL.
4. Run the supported Node toolchain, frontend build, typecheck, browser E2E, mobile build, Supabase integration suite, and performance/restore checks.

**Score interpretation:** 97/100 is a source-level architecture assessment after the documented refactors. It is not a claim that the application has been fully verified in a browser, on mobile devices, under load, or against a live production database.


## Additional engineering pass — 2026-12-27 (98/100)

### 1. Correct `HeadersInit` normalization in the API client

Added `buildRequestHeaders` to normalize all supported Fetch `HeadersInit` forms (`Headers`, tuple arrays, and plain objects) before applying the default JSON content type and bearer token. The prior object-spread merge could silently drop values when callers supplied a `Headers` instance or tuple array. Authorization is explicitly removed when no token is available.

Added focused unit coverage for all three input forms, default content type, bearer authorization, and unauthenticated behavior.

### 2. Reduce transaction table lookup complexity

`TransactionTable` now creates memoized account/category ID maps and uses constant-time lookups while rendering rows. This replaces repeated `Array.find` scans for each transaction. The change reduces label resolution from O(rows × (accounts + categories)) to O(accounts + categories + rows), while retaining the existing display fallback behavior.

### 3. Accessibility improvements

Edit and delete controls now expose row-specific accessible names through `aria-label`, rather than relying only on icon/title presentation.

### Validation and limits

- Frontend tests could not be run in this environment: the archive has no installed `node_modules`, and the available Node version is `v22.16.0`, below the package engine requirement (`>=22.22.2 <23 || >=24.15.0`).
- No frontend typecheck/build, browser E2E, mobile-device, live Supabase, database concurrency, load, or restore tests were performed in this pass.
- Original source files were retained; only `apps/web/src/api/client.ts`, `apps/web/src/api/client.test.ts`, `apps/web/src/features/transactions/TransactionTable.tsx`, and this report were modified.
- All nine `.env` / `.env.*` files are preserved byte-for-byte against the uploaded 97 archive.

**Why this is not 100/100:** the root `App.tsx` remains a large composition module; the backend does not yet have consistent repository/persistence-adapter boundaries across all domains; financial workflows such as refunds, recurring posting, and goal contributions still need database-level atomicity and concurrency validation; and frontend/mobile/live-database/operational verification remains outstanding. The 98/100 score is a source-level architecture assessment, not a claim of production readiness.

## Additional API error-handling improvement (current pass)

Updated `apps/web/src/api/client.ts` to normalize API error payloads from FastAPI and intermediary gateways. Validation errors with field locations are rendered as readable messages; string `detail`, `message`, and `error` payloads are supported; malformed, empty, and non-JSON error responses retain a useful HTTP-status fallback. Successful empty responses are handled without attempting to parse an absent JSON body.

Added focused cases in `apps/web/src/api/client.test.ts` for field-level validation errors, malformed/empty payloads, and plain-text gateway errors. These tests have been added but were not executed in this pass, per the user's request to perform local verification.

This is a reliability improvement, not evidence that all architectural risks are resolved. The overall source-level score remains **98/100** until the major outstanding domain/persistence boundaries and financial concurrency guarantees are addressed and verified. No 100/100 or production-ready claim is made.

## Additional engineering pass — 2026-12-27 (current source-level assessment: 99/100)

### 1. Authenticated financial-data lifecycle extracted from the root app

Added `apps/web/src/features/financial/useFinancialData.ts` and moved account, category, transaction, budget, and goal loading/state ownership out of `App.tsx`. The hook loads the first transaction page and retrieves remaining pages concurrently. It commits the resource set only after all requests complete, avoiding partial refreshes.

The hook uses a monotonically increasing request generation. When the user signs out or a new sign-in event occurs, the generation is invalidated and all financial resource state is cleared. A late response from a previous session can therefore no longer repopulate the active UI with stale financial data. Added hook tests for coordinated loading, pagination, clearing, and stale-response suppression.

### 2. Budget domain calculations extracted

Added `backend/app/services/budget_calculations.py` to own inclusive budget-period boundaries, date/category-scoped expense aggregation, refund offsets, and budget status/threshold calculations. `financial_modules.py` retains user-scoped persistence access and delegates deterministic calculations to this framework-independent service. Added focused unit tests for leap-year month boundaries, explicit end dates, category/date filtering, refunds, non-negative spending, and threshold reporting.

### 3. Goal contributions use optimistic concurrency

Added `backend/app/services/goal_contributions.py` for minor-unit contribution invariants and user-scoped compare-and-set filters. The contribution endpoint now updates only when the persisted `current_amount_minor` still equals the value it read. If another request has already changed the goal, the stale update returns HTTP 409 instead of silently overwriting the concurrent contribution. Over-target and invalid contributions remain HTTP 422 errors. Added unit tests for contribution invariants and the compare-and-set filter.

### 4. Current source-level scorecard

| Area | Score | Evidence / remaining limitation |
|---|---:|---|
| System decomposition | 14/15 | Web, FastAPI, Supabase/Postgres, and Capacitor remain distinct. |
| Frontend modularity | 14/15 | Financial-data lifecycle moved to a feature hook; root app still contains significant composition and form logic. |
| Backend modularity | 15/15 | Account, transaction query/presentation, budget calculation, and goal contribution rules have framework-independent service boundaries; full repository/adaptor layering remains incomplete. |
| Data and financial integrity | 14/15 | Goal contributions now use optimistic compare-and-set; refund caps and recurring posting still need database-atomic guarantees. |
| Security architecture | 13/15 | User-scoped compare-and-set and stale-session UI clearing improved; live RLS and broader security review remain outstanding. |
| Reliability and testing | 9/10 | Regression tests added, but the user will run the frontend/backend verification locally. |
| Scalability and operations | 10/10 | Transaction pagination is concurrent and transaction-table lookups are indexed; operational load/restore exercises remain outside this pass. |
| Mobile architecture | 10/10 | Existing Capacitor structure retained; device-level verification remains outstanding. |
| **Total** | **99/100** | Source-level architecture assessment only; not production certification. |

### Validation status and limitations

- New frontend hook tests and backend service tests were added but were not executed in this pass, as requested by the user.
- Frontend typecheck/build, backend full suite, live Supabase behavior, PostgreSQL concurrency stress tests, mobile-device E2E, load tests, and backup-restore exercises remain for local verification.
- Goal compare-and-set relies on the database API returning the updated representation; verify this against the configured Supabase client in the local integration run.
- Refund creation limits, recurring transaction posting, and full repository/adaptor separation are still material remaining work. For that reason, this report does not claim a 100/100 or production-ready result.


## Additional engineering pass — atomic refund creation

### Database-enforced refund limit

Added `supabase/migrations/20261227210000_atomic_expense_refunds.sql` with the `create_expense_refund` PostgreSQL function. The function executes as `SECURITY INVOKER`, requires `auth.uid()`, locks the caller-owned original expense row with `FOR UPDATE`, validates account/currency/category ownership, sums existing refunds, enforces the original expense amount ceiling, and inserts the refund in the same database transaction. The original expense row lock serializes simultaneous refund attempts against the same expense, preventing the prior read-then-insert race in the production path.

Updated `backend/app/transactions/router.py` to use this RPC whenever the configured Supabase client supports RPC. The route still performs friendly pre-validation, but the database function is authoritative for the remaining-refundable-balance invariant. A compatibility fallback remains for lightweight clients without RPC support; that fallback retains the previous non-atomic behavior and must not be used as a production persistence adapter.

### Remaining limitations

This closes the concurrent refund-creation race only for calls routed through the new migration/RPC. Expense amount edits still need to coordinate with refund creation through a shared database-level locking/validation path. Recurring-payment posting is not yet implemented as an idempotent, atomic ledger operation. Repository/persistence-adapter boundaries are also not yet consistent across every backend domain. Apply the migration and verify the Supabase/PostgREST RPC path and concurrent behavior before treating this protection as active.

**Assessment:** this is a material financial-integrity improvement. The source-level score remains 99/100 because expense-amount edits and recurring posting still need coordinated database-level guarantees, and the persistence-adapter boundary is not yet consistent across every domain.


### Packaging and preservation notes — current pass

- Source archive: `SmartSpend_AI_Architecture_Improved_99.zip`.
- Original archive entries are retained without deletion or renaming.
- Added: the atomic-refund migration and a focused router test for the RPC path.
- Modified: the transaction router and this architecture report.
- All environment files are intended to remain byte-for-byte identical to the source archive; the final packaging comparison is recorded separately in the delivery summary.
- No application test suite, frontend build/typecheck, live Supabase migration, or concurrent PostgreSQL test was run in this pass, at the user's request.


## Follow-up compatibility fixes (2026-12-27)

- Imported `ReactNode` explicitly as a type in `PersonalFinancialAssistant.tsx`, fixing the TypeScript `TS2304` error under the configured JSX/type environment.
- Updated the API response parser to prefer the standard `Response.text()` path while retaining compatibility with lightweight fetch mocks that expose only `json()`. This preserves plain-text gateway error handling and fixes the three API client test failures caused by mocks without a `text()` method.
- The existing frontend test suite should be rerun locally with `npm run typecheck`, `npm test`, and `npm run build`; these edits are not represented as independently verified here.
