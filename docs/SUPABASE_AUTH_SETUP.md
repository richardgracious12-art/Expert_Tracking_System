# SmartSpend AI — Supabase Auth and Protected Routes

## What is wired

- Supabase Auth is the frontend identity provider for email/password signup, login, password recovery, and Google OAuth.
- The React app restores the Supabase session on startup. Without a valid session, it renders the authentication screen instead of the finance dashboard.
- The frontend exchanges a verified Supabase access token with `POST /auth/supabase/exchange`. The API verifies the token against Supabase Auth before issuing its existing short-lived backend API session.
- Existing FastAPI business endpoints continue to require the backend bearer token through `current_user`. Requests without a valid token receive HTTP 401.
- Supabase's existing RLS policies remain enabled in the database. This auth integration does not yet move the SQLAlchemy account/category/transaction repositories to Supabase PostgREST; that is a separate data-layer integration task. Do not describe the current API data path as RLS-enforced until that migration is complete.

## Frontend configuration

Copy `apps/web/.env.example` to `apps/web/.env.local` and set:

- `VITE_SUPABASE_URL` to the project URL.
- `VITE_SUPABASE_ANON_KEY` to the Supabase publishable key (`sb_publishable_...`) or legacy anon key.
- `VITE_API_URL` to the FastAPI origin.

Never put a Supabase secret or service-role key in a `VITE_` variable.

## Backend configuration

Copy `backend/.env.example` to `backend/.env` and set the same project URL and publishable/legacy anon key. Set a unique random `SECRET_KEY` (32+ characters) before deployment. Keep `.env` and `.env.local` out of source control and ZIP distributions.

## Supabase Dashboard settings

In Authentication → URL Configuration:
- Set the Site URL to the deployed SmartSpend dashboard URL.
- Add the local frontend URL (for example `http://localhost:5173/`) and the deployed dashboard URL (including its route, such as `https://your-domain.example/app/`) to Redirect URLs.
- Add the Android callback exactly: `com.smartspend.ai://auth/callback`.

In Google Cloud Console → APIs & Services → Credentials → the OAuth 2.0 Web client used by Supabase:
- Under Authorized redirect URIs, add the Supabase callback URL shown in Supabase Authentication → Providers → Google. It normally has this form: `https://<project-ref>.supabase.co/auth/v1/callback`.
- Do not add the website URL or Android custom-scheme URL as Google's authorized redirect URI. Google redirects to Supabase; Supabase then redirects to the website or Android app.
- Confirm the same Google Client ID and Client Secret are configured in Supabase Authentication → Providers → Google.

In Supabase Authentication → Providers:
- Enable Email if using email/password.
- Enable Google and configure the Google OAuth client credentials.
- Configure email confirmation and password recovery email templates to return to an allowed frontend URL.

The web app now returns OAuth users to the exact current dashboard route. The Capacitor Android app opens the Google flow in the system browser and receives the authorization code through the `com.smartspend.ai://auth/callback` Android deep link.

## Local run

1. Start FastAPI from `backend` using `uvicorn app.main:app --reload --port 8000`.
2. Start Vite from `apps/web` using `npm run dev`.
3. Register with email/password. If email confirmation is enabled, confirm the email before signing in.
4. Verify login, refresh the page, sign out, and try opening the dashboard while signed out.

## Security boundaries

- Supabase's publishable/anon key is intended for public clients; it is not a secret. RLS is the data authorization boundary for direct Supabase Data API calls.
- The backend exchange endpoint verifies the Supabase token with `/auth/v1/user`; it does not trust a user ID supplied by the browser.
- Protected API routes use the backend session and `current_user`.
- The current SQLAlchemy repositories still use the backend database. The Supabase RLS policies do not protect those local SQLAlchemy queries. The next integration step is to migrate these repositories to user-token-scoped Supabase Data API requests (or an equivalent verified RLS-aware connection) before claiming end-to-end RLS protection.
