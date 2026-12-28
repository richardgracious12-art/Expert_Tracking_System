# Phase 11 — OCR and Voice-Based Expense Input

## Delivered in this source archive

Phase 11 extends the existing receipt and transaction modules without changing the existing database schema or requiring new secrets.

### Receipt workflow
1. The web app uploads a JPG, PNG, WEBP or PDF (maximum 10 MB) into the existing private `receipts` Supabase Storage bucket, under the authenticated user's UUID folder.
2. It creates the existing `receipts` metadata record using the existing authenticated API.
3. The backend downloads the object through Supabase Storage using the caller's JWT (no service-role key).
4. Local OCR extracts text and heuristics identify a likely merchant, date, total and tax.
5. The existing receipt record is updated with the OCR engine, raw text, extracted fields, confidence flags and status.
6. A user can review the extracted merchant/date/total, select an account and explicitly create an expense. The UI checks for a possible duplicate first and asks before proceeding if a match exists.
7. Receipt status becomes `confirmed` after transaction creation.

The mobile camera workflow uses the same private bucket and receipt API. OCR failures do not delete the uploaded image or metadata record.

### OCR runtime requirement
The backend uses Tesseract locally through `pytesseract` and Pillow. This avoids sending private receipts to an external OCR provider and does not require an API key.

Install Python dependencies in the backend virtual environment:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Install the Tesseract OCR application on Windows (the Python package alone is not the OCR engine). Install the official Windows build, ensure `tesseract.exe` is on PATH, then open a new terminal and verify:

```powershell
tesseract --version
```

Restart FastAPI after installing it. If Tesseract is not installed or discoverable, receipt upload still works; scanning returns a clear setup error and preserves the receipt for retry. Image-only/scanned PDFs are not rasterized in this version; searchable PDFs are supported through `pypdf`. For scanned PDFs, export a page to an image and upload that image.

### Voice workflow
- Web: the Receipts workspace includes a microphone-powered voice entry using the browser Web Speech API (`en-IN`) where supported, plus a typed fallback.
- Mobile: the Voice Expense Entry area accepts text and Android/iOS keyboard dictation (tap the microphone on the device keyboard where available); this avoids bundling a native speech SDK or requiring an API credential.
- Both clients send the transcript to `POST /ai/expense-input/voice/parse`.
- The backend extracts amount, income/expense intent, relative date, a likely existing category and optional merchant. It returns a preview only. It never creates a transaction.
- The user must review and then enter/confirm the transaction through the existing Add Transaction flow.

Speech recognition and NLP are intentionally separate: the client/device converts speech to text; the authenticated backend interprets the text.

## API

### `POST /ai/expense-input/receipt/{receipt_id}/scan`
Authenticated. Scans a receipt already registered in the user's private bucket. Returns the updated receipt, extracted raw text (truncated to 30,000 characters) and a review reminder.

### `POST /ai/expense-input/voice/parse`
Authenticated JSON body:

```json
{"transcript":"I spent 250 rupees on lunch today"}
```

Returns structured expense suggestions and `needs_review: true`. Does not create a transaction.

### `POST /ai/expense-input/duplicates/check`
Authenticated JSON body includes amount, date, description and optional merchant. Searches only the authenticated user's same-day expense records and returns possible matches. It is a warning signal, not a hard block; the UI asks the user before proceeding.

## Privacy and safety
- All endpoints require a valid Supabase access token.
- Receipt metadata reads/updates are filtered by both receipt ID and authenticated user ID.
- Receipt object paths must begin with the authenticated user's UUID.
- Private Storage download uses the caller JWT and existing Storage RLS; no privileged server key is used.
- Receipt contents are processed locally by Tesseract, not sent to an LLM or third-party OCR API.
- Voice parsing is deterministic and does not send transcripts to a third-party AI provider.
- OCR results are estimates. Amount, date, merchant and category must be reviewed by the user.
- Duplicate detection is advisory and does not silently suppress legitimate repeated purchases.

## Phase 11 test coverage and acceptance

Automated backend tests cover receipt field parsing and missing-field handling. Run:

```powershell
cd backend
python -m pytest -q
```

The supplied build environment ran **39 passed, 10 skipped** for the backend suite. The skipped tests are existing environment-dependent tests and are not counted as passing.

Web TypeScript validation ran successfully (`npm run typecheck`). A production build could not be completed in this build environment because the uploaded dependency tree lacked the Linux Rollup optional binary; the archive should be installed cleanly with `npm ci` on the target Windows machine using the supported Node version listed in the root README. The current environment's Node 22.16.0 is below the project's locked Node 22 minimum (22.22.2), so the web production build and mobile TypeScript/device build remain target-machine acceptance checks.

## Known limitations / next acceptance steps
- OCR accuracy varies with image quality, skew, thermal-printer fonts, mixed-language receipts and unusual layouts. Always review the preview.
- The current extraction parser handles common date/amount labels but is not a full invoice line-item understanding model; `extracted_items` is presently an empty list.
- Mobile camera upload and OCR call are integrated. Mobile voice input uses OS keyboard dictation rather than an in-app native recording/ASR SDK.
- Apply no database migration for Phase 11: the existing `receipts` table already contains OCR columns and the existing private bucket migration already defines user-scoped Storage policies.
- After setting up Tesseract on Windows, verify a real receipt using both web and Android. Then verify transaction creation, duplicate warning, and the resulting dashboard totals with a test account.
