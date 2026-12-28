# Phase 8 — ML-Based Transaction Categorization

## Status

Phase 8 source implementation is integrated into the existing Phase 0–7 SmartSpend AI project. Automated backend tests and TypeScript checks were run in the build environment; live Supabase migration/application testing and a Windows/Android device retest remain user-side acceptance steps.

## Delivered functionality

- TF-IDF text feature extraction with word unigrams and bigrams.
- Logistic Regression multi-class classifier.
- Generic starter examples for the standard SmartSpend income and expense categories.
- Personalisation from the authenticated user's own already-categorised transactions only.
- Optional user correction feedback, persisted in a user-owned Supabase table and reused as labelled examples for that same user on later predictions.
- Prediction confidence, top alternatives, model version and training-sample counts returned by the API.
- FastAPI integration shared by the web and mobile clients.
- Web transaction creation includes an **Suggest category with AI** action.
- Mobile transaction creation includes the same AI suggestion action.
- User can override a suggestion; when a different category is selected and the transaction is saved, the correction is submitted as optional training feedback.
- Automated unit tests for text cleaning, a representative food-delivery prediction and use of user-labelled examples.

## Architecture

`React web / Expo mobile → FastAPI /ai/categorization/predict → per-request TF-IDF + Logistic Regression → suggested category + confidence → user accepts or changes → transaction saved through existing transaction API`.

The model is trained at request time from generic starter examples plus at most 500 labelled transactions and 500 feedback examples for the currently authenticated user. Training text is not shared across users. The implementation does not use transaction amount as a prediction feature; the amount is retained only as optional feedback metadata. Prediction is based on description and merchant text.

## API endpoints

### `POST /ai/categorization/predict`

Request:

```json
{
  "description": "Swiggy dinner order",
  "merchant": "Swiggy",
  "transaction_type": "expense"
}
```

Returns `category_id`, `category_name`, `confidence` (0–1), up to three ranked alternatives, `model_version`, and training sample counts.

### `POST /ai/categorization/feedback`

Accepts the description, transaction type, predicted category (optional), corrected category, and optional amount. The authenticated user can only save a correction to a category visible to that user and valid for the transaction type.

## Database migration

Apply `supabase/migrations/20261223190000_transaction_category_feedback.sql` to the same Supabase project used by this installation before expecting correction feedback to persist. It creates `transaction_category_feedback`, enables RLS, and grants each authenticated user access only to their own feedback rows. Prediction remains available before the migration is applied, but stored corrections will not be available until it is applied.

## Automated verification in the build environment

- Backend: `26 passed, 10 skipped` (the skipped tests require external Supabase configuration/integration).
- Phase 8 ML unit tests: `3 passed`.
- Web TypeScript: `npm run typecheck` passed.
- Mobile TypeScript: `tsc --noEmit` passed.
- Web production build could not be completed in this Linux build environment because the archive's installed Rollup optional native dependency was Windows-specific. Reinstall dependencies on the target Windows laptop with the supported Node version and run the build command in the setup guide.
- Expo Doctor / physical Android retest was not run for this Phase 8 archive. The existing mobile Expo SDK configuration was left unchanged.

## Known limitations / responsible interpretation

- Starter examples are generic bootstrap examples, not actual user spending data.
- Confidence is a model probability, not a guarantee of correctness. The UI should present it as a suggestion, never silently override the user's choice.
- Accuracy metrics must be measured on a held-out, correctly labelled dataset before reporting a real-world accuracy claim. The small starter corpus is not sufficient to claim production-grade accuracy.
- Feedback is collected for future predictions; the model is retrained at prediction time, not after every correction through a background job.
