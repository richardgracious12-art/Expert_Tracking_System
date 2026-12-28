# Gemini Financial Assistant setup

The existing Phase 10 `/ai/assistant/chat` endpoint now uses Gemini for conversational
understanding and response generation. The FastAPI backend retrieves transactions for
the authenticated user, computes date-period and category summaries from `amount_minor`
(paise/cents) in Python, and sends the minimum analysis context needed for the answer.
The Gemini API key is never sent to web or mobile clients.

## Configure the key

1. Create a Gemini API key in Google AI Studio: https://aistudio.google.com/app/apikey
2. Open `backend/.env`.
3. Add these two lines without deleting or changing any existing entries:

   ```env
   GEMINI_API_KEY=your_actual_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```

4. Restart the FastAPI backend.

Do not put the Gemini key in `apps/web/.env`, `apps/mobile/.env`, frontend source,
or any `EXPO_PUBLIC_` / `VITE_` variable. Do not commit the real key to a public repository.

## What is sent to Gemini

The backend sends the user's question, up to ten recent conversation turns, and a
bounded financial context generated from that user's own transaction rows. The context
contains period totals by currency, category breakdowns, and at most 100 recent
transaction descriptions/merchant labels. Supabase credentials, access tokens, account
credentials, and other users' records are not sent.

The backend remains responsible for authentication, user scoping, database retrieval,
and monetary conversion. Gemini is instructed not to invent amounts and to treat
transaction descriptions as untrusted content. AI responses should still be reviewed;
the assistant is for planning insights, not professional financial advice.

## Troubleshooting

- HTTP 503: `GEMINI_API_KEY` is missing from `backend/.env`.
- HTTP 502: verify the key, model availability, API enablement, and backend logs.
- HTTP 504: Gemini did not respond within the configured timeout.
- If the API key was exposed in a frontend bundle or public repository, revoke it and
  create a replacement in Google AI Studio.
