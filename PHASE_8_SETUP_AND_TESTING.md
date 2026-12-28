# Phase 8 — Setup and manual verification

## 1. Preserve existing configuration

The Phase 8 source update does not require new environment variables. Existing `.env` files in the project root, `backend`, `apps/web`, and `apps/mobile` are retained byte-for-byte from the supplied archive. Do not replace them with `.env.example` files.

## 2. Apply the Supabase migration

In the Supabase Dashboard for the same project configured in the existing environment files:

1. Open **SQL Editor**.
2. Create a new query.
3. Copy the complete contents of `supabase/migrations/20261223190000_transaction_category_feedback.sql`.
4. Run it.
5. Confirm the `transaction_category_feedback` table exists and RLS is enabled.

This migration is required for saving user corrections. The prediction endpoint can still provide suggestions without it, but saved corrections will not persist.

## 3. Install backend dependencies

Open PowerShell in the `backend` folder. Use Python 3.13 (or a supported Python version with compatible scikit-learn wheels):

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `.venv` already exists, activate it and run the last two commands. Do not create a second virtual environment inside the existing one.

Start the backend:

```powershell
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 4. Start the web app

Open a second PowerShell window:

```powershell
cd "<EXTRACTED_PROJECT_FOLDER>\apps\web"
npm ci
npm run typecheck
npm run build
npm run dev -- --host 0.0.0.0
```

Open `http://localhost:5173` in Brave.

Use a Node.js version supported by `apps/web/package.json` (the package declares Node `>=22.22.2 <23` or `>=24.15.0`). If npm reports an engine warning on Node 22.16.0, update Node before relying on build results.

## 5. Start the mobile app

Open a third PowerShell window:

```powershell
cd "<EXTRACTED_PROJECT_FOLDER>\apps\mobile"
npm ci
npx expo-doctor
npx expo start --clear --lan
```

Open the project using the Expo Go version compatible with the project's existing Expo SDK 54 setup. Do not upgrade the Expo SDK as part of Phase 8 unless deliberately planning a separate compatibility upgrade.

## 6. Test AI categorization on the web and mobile apps

For each platform:

1. Sign in with the same existing test account.
2. Open **Add transaction**.
3. Select Expense or Income.
4. Enter a meaningful description such as `Swiggy dinner order`, `Uber ride`, `electricity bill`, or `monthly salary`.
5. Press **Suggest category with AI**.
6. Review the suggested category and confidence.
7. Accept the suggestion or manually select the correct category.
8. Save the transaction.
9. If you changed the predicted category, the app attempts to save that correction as feedback.
10. Repeat a similar prediction to verify that the user-specific labelled examples can contribute to later predictions.

Also verify that normal transaction saving still works when the AI endpoint is unavailable; the AI suggestion is optional and must not block manual category selection.

## 7. API checks

Open `http://localhost:8000/docs` and inspect the **AI categorization** tag. Both endpoints require the same Supabase bearer token as the other protected API endpoints.

- `POST /ai/categorization/predict`
- `POST /ai/categorization/feedback`

## 8. Automated checks

Backend:

```powershell
cd "<EXTRACTED_PROJECT_FOLDER>\backend"
.\.venv\Scripts\Activate.ps1
python -m pytest -q
```

Web:

```powershell
cd "<EXTRACTED_PROJECT_FOLDER>\apps\web"
npm run typecheck
npm run build
```

Mobile:

```powershell
cd "<EXTRACTED_PROJECT_FOLDER>\apps\mobile"
npx tsc --noEmit
npx expo-doctor
```

## 9. Troubleshooting

- `503` or `502` from the prediction endpoint: check backend terminal and existing Supabase connectivity/configuration.
- No categories: make sure the signed-in user has active expense/income categories.
- Feedback says migration is required: apply the Phase 8 SQL migration to the configured Supabase project.
- Incorrect category: manually select the right category. The correction is stored as a user-specific training example when the migration is applied.
- A low confidence score means the model is uncertain. Do not treat the suggestion as definitive.
