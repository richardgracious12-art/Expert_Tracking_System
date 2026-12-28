# Phase 12 Setup and Testing

1. Install the backend requirements from `backend/requirements.txt` and web dependencies from `apps/web` using `npm ci`.
2. Review `supabase/migrations/20261224180000_phase12_advanced_features.sql`, then apply it manually to the intended development Supabase project. It has not been applied by this package build.
3. Restart the API. No new environment variable is required; existing `.env` files are unchanged.
4. Open the web app and choose **Advanced tools**. The authenticated user can view health scoring, run scenarios, view clustering readiness and manage notification preferences.
5. Test `GET /advanced/financial-health`, `POST /advanced/scenario`, `GET /advanced/spending-clusters`, `POST /advanced/currency/convert`, `GET/PUT /advanced/notification-preferences`, shared group endpoints and `POST /advanced/ml/explain` through `/docs` with a valid bearer token.
6. Currency conversion requires internet access. SMTP must already be configured for email delivery. Push token registration alone does not send notifications; a provider dispatch worker is a deployment requirement.
7. Verify RLS with two test users before enabling shared expenses. Test owner/member/viewer boundaries, especially membership changes and group visibility.

The financial health score is an awareness indicator, not a credit score or financial advice. It uses 12 months of transactions and refuses to aggregate mixed currencies.
