# Phase 10 — AI-Powered Personal Financial Assistant

## Delivered scope
- Added an authenticated `POST /ai/assistant/chat` API endpoint.
- The endpoint reads at most 365 days of transactions for the authenticated user through the request-scoped Supabase client. The caller JWT is forwarded so existing Row Level Security remains authoritative.
- Added deterministic, explainable responses for spending/category breakdowns, income, month-to-month trends, and budget-review questions.
- Added a Financial Assistant workspace to the web app and an assistant card in the mobile app's More section.
- Added unit tests for data-backed answers, empty histories, and safe month comparisons.

## Design and privacy
This phase uses a local deterministic analysis engine, not a third-party LLM. It requires no new environment variables, secrets, Supabase tables, or migrations. It does not make investment recommendations. Responses are descriptive planning insights based on recorded transactions and can be incomplete if transaction records are missing or misclassified. User scoping is enforced by the existing authenticated Supabase client and RLS.

## API
`POST /ai/assistant/chat`

Request:
```json
{"question":"Where did I spend the most in the last 30 days?"}
```

Response fields:
- `answer`: natural-language explanation based on the caller's transactions
- `data_available`: whether usable transaction data was found
- `metrics`: current-month expense/income totals and transaction count
- `suggestions`: suggested follow-up questions
- `disclaimer`: planning-only notice

## Verification
Backend suite in the build environment: 34 passed, 10 skipped.
The skipped tests are existing environment-dependent tests. Web and Android production builds must still be run on the user's Windows machine after `npm ci`; the build environment could not complete the web dependency/build check. Live Supabase authorization and physical-device acceptance remain user-side checks.
