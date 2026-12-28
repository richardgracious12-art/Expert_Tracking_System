# SmartSpend AI Assistant Upgrade

This upgrade expands the existing Gemini-powered Financial Assistant without changing the application's environment files, authentication, database schema, transaction write paths, or existing budget/goal management endpoints.

## Included improvements

- Expanded verified financial context with 7-, 30-, 90-, and 180-day summaries plus existing calendar periods.
- Read-only access to the signed-in user's existing budgets and savings goals for assistant explanations.
- Deterministic 90-day category spending baselines, separated by currency.
- Existing forecast and unusual-activity analysis supplied to the assistant as planning context. Forecasting is restricted to INR rows because that forecasting implementation reports INR minor units.
- Data-based recommendation prompts, including category concentration, budget-versus-history checks, and goal contribution pacing, with clear separation between historical facts, estimates, and suggestions.
- Ninety-day monthly income, expense, and refund baselines, kept separate by currency.
- Budget planning guidance based on observed monthly category averages. The assistant does not create or modify budgets; it presents a proposal only.
- Per-account conversation history persisted in the browser, bounded to the most recent 20 messages. Only the latest 10 messages are sent with a request. Current financial facts are always fetched again from the authenticated backend.
- A Clear conversation control.
- Backward-compatible deterministic analytics output and regression tests.

## Validation performed

- Backend Python compilation: passed.
- Backend test suite: 37 passed, 10 skipped.
- Frontend TypeScript type-check (`tsc --noEmit`): passed.
- All 7 `.env` / `.env.example` files: SHA-256 hashes match the source ZIP exactly.

A production Vite build could not be run in this Linux validation environment because the uploaded `node_modules` contains Windows Rollup binaries and does not include the Linux optional Rollup binary. On the target Windows machine, use the existing lockfile with `npm ci` before running `npm run build`.

## Important behaviour

- Forecasts are estimates, not guarantees.
- Unusual-activity flags are prompts to review a transaction, not fraud determinations.
- Suggested category baselines are planning references, not saved budgets.
- The assistant never claims to have created or changed budgets or goals.
- No `.env` or `.env.example` file was edited.
