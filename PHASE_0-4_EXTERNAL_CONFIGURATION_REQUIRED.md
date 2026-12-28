# Manual Configuration Required to Finish Phase 0–4

Do not paste secrets into chat. Use local `.env` files or your secret manager.

## 1. Supabase project details

Needed to align and test the production database/auth integration:

- Supabase Project URL.
- Supabase anon/publishable key.
- PostgreSQL connection string (prefer the pooler connection string for the deployed backend).
- Confirmation that a separate test project/database can be used for migration and RLS tests.

The service-role key is not required for ordinary frontend requests and must never be placed in frontend environment variables. If a privileged server-side operation is genuinely required later, configure it only in a server-side secret store.

## 2. Google OAuth

- Google OAuth Client ID.
- Google OAuth Client Secret.
- Authorized redirect URL configured in Google Cloud and Supabase.
- Google provider enabled in Supabase Auth.

Keep the client secret in the backend/Supabase provider settings only.

## 3. Password-reset email

One of:
- SMTP host, port, username, password and verified sender address; or
- Confirmation that Supabase Auth email recovery will be the authoritative reset provider.

Do not share SMTP passwords in this chat. Add them to `backend/.env` locally.

## 4. Frontend local configuration

Create `apps/web/.env.local` with:

```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://YOUR_PROJECT.supabase.co
VITE_SUPABASE_ANON_KEY=YOUR_SUPABASE_ANON_KEY
```

## 5. Backend local configuration

Create `backend/.env` with a strong random secret and your selected database/provider settings. See `.env.example` for variable names.
