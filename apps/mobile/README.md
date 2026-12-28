# SmartSpend AI Android app (Capacitor)

The installable Android app is a native Android WebView shell powered by **the exact React dashboard in `apps/web`**.
It is not an Expo Go app and does not use the separate marketing/download site as its app UI.

- Dashboard source: `../web`
- Built dashboard assets: `../web/dist`
- Capacitor configuration: `capacitor.config.ts`
- Android project: generated in `android/` by `npm run android:add`

## First-time setup (Windows PowerShell)

Run from the repository root:

```powershell
cd apps/web
npm ci
npm run typecheck
npm run build

cd ..\mobile
npm install
npm run android:add
npm run android:sync
npm run android:open
```

In Android Studio, allow Gradle sync to finish, then choose **Build > Build Bundle(s) / APK(s) > Build APK(s)**.
The debug APK is normally created at `apps/mobile/android/app/build/outputs/apk/debug/app-debug.apk`.

## Rebuild after web changes

```powershell
cd apps/mobile
npm run android:sync
npm run android:open
```

Then build the APK again in Android Studio, or run `npm run android:debug` from PowerShell after Android Studio has installed/configured the Android SDK and Gradle prerequisites.

## Production release

Configure the production Vite variables in `apps/web/.env.production` before building:

- `VITE_API_URL` — public HTTPS FastAPI URL (not localhost or a LAN IP)
- `VITE_SUPABASE_URL` — Supabase project URL
- `VITE_SUPABASE_ANON_KEY` — Supabase publishable/anon key only
- `VITE_SUPABASE_RECEIPTS_BUCKET` — usually `receipts`

These values are embedded in the client bundle/APK. Never put a Supabase service-role key, backend secret, Gemini key, SMTP password, or Redis credential here.

Build and sync the production dashboard:

```powershell
cd apps/web
npm ci
npm run typecheck
npm run build

cd ..\mobile
npm install
npm run android:sync
```

For a signed release APK, configure a signing key in Android Studio/Gradle and build the `release` variant. Do not distribute an unsigned debug APK as a public production release.

## Important behavior

The APK includes the dashboard UI and client code locally, so it opens without Expo Go and does not need the public dashboard website to load its UI. Sign-in, financial records, AI endpoints, receipt storage and other server-backed functions still require internet access and a deployed HTTPS backend/Supabase project. The app is not an offline copy of the backend.

The older React Native/Expo implementation is retained under `legacy-expo/` for reference only; it is not used to build this APK.
