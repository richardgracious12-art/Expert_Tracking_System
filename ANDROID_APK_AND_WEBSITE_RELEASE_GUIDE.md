# SmartSpend AI — Production Backend, Android APK and Download Website

This distribution bundle contains three separate deployable parts:

- `backend/` — FastAPI service (Render Blueprint is provided in `render.yaml`).
- `apps/mobile/` — Expo / React Native Android application.
- `apps/website/` — public marketing and APK download website.
- `apps/web/` — authenticated web dashboard.

## Important: private environment files are preserved

The existing `.env` and `.env.local` files from the supplied archive have been preserved byte-for-byte. They are local configuration files, not production deployment configuration.

**Treat this ZIP as confidential.** It contains private environment files. Do not upload this ZIP to a public Git repository, publish it as a download, or send it to anyone. Keep the private `.env` files out of Git. Never put a Supabase service-role/secret key, backend `SECRET_KEY`, Gemini key, SMTP password, or Redis credential in the mobile app or website.

The mobile app's `EXPO_PUBLIC_SUPABASE_ANON_KEY` is a client-side publishable/anon key and will be embedded in the APK. It must be protected by correct Supabase RLS policies; it is not a service-role key.

## 1. Production status and required owner actions

The source bundle is prepared for deployment, but this archive cannot deploy services or create a public APK by itself. Those steps require access to your hosting accounts and production configuration.

The supplied local configuration currently points the mobile app to a private LAN address and the web dashboard to localhost. Those addresses are development-only. Do not use them in a publicly distributed APK.

Before a production APK can work, you must have:
1. A public HTTPS URL for the FastAPI backend.
2. The matching Supabase project URL and publishable/anon key.
3. A production Redis connection URL, because the backend deliberately refuses to start in production without Redis-backed rate limiting.
4. A deployed dashboard/site origin for the backend CORS allowlist.

## 2. Deploy the FastAPI backend on Render

A Render Blueprint is included at the repository root as `render.yaml`. It builds `backend/Dockerfile` and uses `/health/ready` as its readiness endpoint.

1. Put this project in a **private** GitHub repository. Do not commit `.env`, `.env.local`, `.env.production`, credentials, or database backups.
2. In Render, create a new Blueprint deployment and select that repository.
3. Review the `smartspend-api` web service from `render.yaml`.
4. Add the required values in the Render service Environment page:
   - `SUPABASE_URL`: the same Supabase project used by the web and mobile clients.
   - `SUPABASE_ANON_KEY`: that project's publishable/legacy anon key (never a service-role key).
   - `FRONTEND_ORIGIN`: comma-separated HTTPS origins for the deployed dashboard and any browser frontend that calls the API.
   - `REDIS_URL`: a valid Redis connection URL from a managed Redis provider. The backend requires Redis in production.
   - `GEMINI_API_KEY`: optional; only if AI assistant features should use Gemini.
   - SMTP values: optional; configure if password-reset email is enabled.
   - `SENTRY_DSN`: optional.
5. `SECRET_KEY` is configured with `generateValue: true` in the Blueprint. Keep the generated value private and stable across deploys.
6. Deploy and wait for the service to become healthy.
7. Verify `https://YOUR-RENDER-SERVICE.onrender.com/health/ready` returns JSON with `"status":"ready"` and `"supabase_configured":true`. Do not proceed if it returns 503 or `not_ready`.

Do not copy the local `backend/.env` wholesale into Render. It is configured for local development (including a local SQLite database and development CORS origin). Set production values in Render's Environment page instead.

The current Blueprint expects an externally managed Redis URL (`REDIS_URL` is marked `sync: false`). Provision Redis separately and supply its private connection URL. Do not put that credential in Git or in the APK.

## 3. Configure EAS production environment for the Android app

The production EAS profile is already set to:
- `environment: production`
- `distribution: internal`
- `android.buildType: apk`
- `autoIncrement: true`

This creates a directly installable APK. "Internal" here means an installable APK distribution; it does not publish the app to Google Play.

In Expo's project dashboard, open the `smartspend-ai` project and add these variables to the **production** environment:

| Variable | Value |
| --- | --- |
| `EXPO_PUBLIC_API_URL` | Public HTTPS URL of the deployed FastAPI service, with no trailing slash |
| `EXPO_PUBLIC_SUPABASE_URL` | Supabase project URL |
| `EXPO_PUBLIC_SUPABASE_ANON_KEY` | Supabase publishable/legacy anon key |
| `EXPO_PUBLIC_SUPABASE_RECEIPTS_BUCKET` | `receipts` (unless your bucket has another name) |

The EAS project ID is already present in `apps/mobile/app.json`. Keep it unchanged.

You can check variable names (not values) with:

```powershell
cd apps/mobile
eas env:list --environment production
```

The four variables above must exist in the `production` environment before building. Remember that `EXPO_PUBLIC_*` variables are embedded into the client app and are visible to anyone who inspects the APK. Never use a Supabase service-role/secret key here.

## 4. Build the standalone APK

From PowerShell:

```powershell
cd apps/mobile
npm ci
npx expo-doctor
npm run typecheck
eas build --platform android --profile production
```

When the build completes, download the `.apk` artifact from the EAS build page. Do not use an older APK created before the production variables were configured.

## 5. Test the APK before publishing

Install the new APK on a physical Android phone. Test at minimum:

- App opens without configuration errors.
- Sign in and sign out.
- Create/read an account and transaction.
- Check balances and transaction history.
- Create/read a budget and savings goal.
- Receipt upload to the private `receipts` bucket and receipt registration/scan.
- AI features that are enabled for the production backend.
- Sign out, restart the app, and confirm session persistence behaves correctly.
- Repeat key API actions using mobile data (not only laptop Wi-Fi).

If the app cannot reach the API, verify the HTTPS backend URL and `/health/ready` before rebuilding. Never solve a production connectivity problem by putting a laptop LAN address into the public APK.

## 6. Publish the APK through the download website

After the APK passes the physical-device tests, copy it to:

`apps/website/public/downloads/smartspend-ai.apk`

The website already checks whether that artifact exists and changes the download status if it is absent.

Set `apps/website/public/site-config.js` to the real deployed web-dashboard URL before launch. The current `/app` value is only a placeholder path and is not a deployed dashboard unless you configure a matching route.

Build the website:

```powershell
cd apps/website
npm install
npm run build
```

Deploy the generated `apps/website/dist/` folder to a static hosting provider. If the APK is too large for the static host or repository, put it in object storage/CDN and change the download anchor in the website to the stable HTTPS APK URL.

## 7. Keep local development configuration separate

- `apps/mobile/.env` remains the local mobile configuration.
- `apps/web/.env.local` remains the local web-dashboard configuration.
- `backend/.env` remains local backend configuration.
- Use EAS production environment variables for the production APK.
- Use Render service environment variables for the production backend.

The mobile client now fails with a clear configuration error if `EXPO_PUBLIC_API_URL` is missing, rather than silently using the Android-emulator-only `10.0.2.2` address.

## 8. Security and release hygiene

- Keep the GitHub repository private while it contains any project-specific private material.
- Confirm `.env` files are ignored by Git before committing.
- Never expose service-role/secret keys in `EXPO_PUBLIC_*` variables.
- Keep Supabase RLS enabled and test cross-user isolation.
- Keep the same Android package ID (`com.smartspend.ai`) and EAS signing credentials for future updates.
- Do not publish a build until backend, Supabase, receipt storage and authentication have been tested on a physical phone.
