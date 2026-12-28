# Phase 11 Setup and Acceptance

1. Keep all existing `.env` files unchanged. Phase 11 adds no required environment variables or API keys.
2. Activate the existing backend virtual environment and install the updated requirements:

   ```powershell
   cd backend
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Install the Tesseract OCR Windows application and ensure `tesseract.exe` is on PATH. Verify with `tesseract --version`, then restart FastAPI.
4. Confirm the existing Supabase migrations (including the private `receipts` bucket migration) are already applied. Phase 11 does not require a new migration.
5. Install web dependencies using a supported Node version from the root README, then run `npm ci`, `npm run typecheck`, `npm test` and `npm run build` in `apps/web`.
6. In `apps/web`, open Receipts, upload a clear receipt image, review extracted fields, select an account and use Create expense. Confirm the duplicate warning with a deliberate repeated test.
7. In the mobile app, open More → Receipts → Capture receipt. Grant camera permission. A successful upload remains saved even if OCR cannot run.
8. In mobile More → Voice expense entry, use the device keyboard microphone to dictate or type an example sentence. Review the preview, then enter and confirm it using Add Transaction.
9. Confirm that only the signed-in user's receipt objects and records are visible. Do not test cross-user access using real data.

## Sample voice phrases
- “I spent 250 rupees on lunch today.”
- “I paid 1,500 rupees for petrol yesterday.”
- “I received 25,000 rupees salary today.”

Always review amount, date, type and category before saving.
