# Phase 10 Setup and Testing

No `.env` changes or database migration are required. Keep the existing backend, web, and mobile environment files as they are.

## Web
1. Open the Financial Assistant item in the sidebar.
2. Ask: "Where did I spend the most in the last 30 days?"
3. Ask: "How much income did I record this month?"
4. Ask: "Compare this month with last month."
5. Confirm that responses reflect the signed-in account's transactions.

## Mobile
1. Open the More tab.
2. Find Personal financial assistant.
3. Ask a spending or income question.
4. Confirm a response appears.

## API
Open `/docs` on the running backend and find `POST /ai/assistant/chat`. It requires the same authenticated bearer session as the other financial endpoints.

## Windows commands
Backend (Terminal 1):
```powershell
cd "C:\path\to\Expense Tracking System\backend"
.\.venv\Scripts\Activate.ps1
python -m pytest -q
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Web (Terminal 2):
```powershell
cd "C:\path\to\Expense Tracking System\apps\web"
npm ci
npm run build
npm run dev -- --host 0.0.0.0
```
Mobile (Terminal 3):
```powershell
cd "C:\path\to\Expense Tracking System\apps\mobile"
npm ci
npx expo-doctor
npx expo start --clear --lan
```
