# SmartSpend AI — Phase 0–7 run guide (Windows + Android)

## Important: existing environment files

This delivery preserves the existing `backend/.env` and `apps/web/.env` files byte-for-byte. Do not overwrite them. The web app's Vite tooling automatically reads `.env`; a separate `.env.local` is not required when `.env` is already present. The mobile `.env` is also retained, but `start_mobile.ps1` supplies the current laptop LAN API address to the Expo process without editing that file.

Keep all Supabase keys private. Only a Supabase publishable/legacy anon key belongs in browser/mobile environment variables. Never put a service-role or secret key in a `VITE_*` or `EXPO_PUBLIC_*` variable.

## Prerequisites

- Windows PowerShell
- Node.js version satisfying the web package engine: `>=22.22.2 <23` or `>=24.15.0`
- Python 3.11+
- Android phone with Expo Go installed
- Laptop and phone on the same non-isolated Wi-Fi network

Check versions:

```powershell
node -v
npm -v
py --version
```

## One-time dependency installation

From the project root (`Expense Tracking System`):

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
cd ..pps\web
npm ci
cd ..\mobile
npm ci
```

If Python 3.13 is not installed, use an installed supported Python version (3.11 or newer) in the `py -3.13` command.

## Start backend and web

From the project root, run:

```powershell
.\start_smartspend.ps1
```

The script opens separate PowerShell windows for FastAPI and Vite and opens the web app in Brave when Brave is installed. It binds FastAPI to `0.0.0.0` so a phone on the same LAN can reach it. Keep both windows open.

Verify on the laptop:

- API health: `http://localhost:8000/health`
- API docs: `http://localhost:8000/docs`
- Web app: `http://localhost:5173`

## Start Android / Expo Go

Open a third PowerShell window at the project root:

```powershell
.\start_mobile.ps1
```

Scan the displayed QR code with Expo Go. The launcher selects a usable laptop IPv4 address and sets `EXPO_PUBLIC_API_URL` for that Expo process only; it does not edit any `.env` file. The phone and laptop must be on the same Wi-Fi. If the QR cannot connect, stop Expo with Ctrl+C and try `npx expo start --tunnel` from `apps\mobile`. Tunnel mode only connects to Expo; the FastAPI API must still be reachable from the phone over the LAN or another secure network path.

## Windows Firewall

If Expo loads but API requests fail, open PowerShell as Administrator and allow inbound TCP 8000 on private networks:

```powershell
New-NetFirewallRule -DisplayName "SmartSpend FastAPI 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
```

Only create this rule on a trusted private network. Remove it when no longer needed:

```powershell
Remove-NetFirewallRule -DisplayName "SmartSpend FastAPI 8000"
```

## Verification commands

Backend (from `backend`, with `.venv` active):

```powershell
pytest -q
```

Web (from `apps\web`):

```powershell
npm run typecheck
npm test
npm run lint
npm run build
```

Mobile (from `apps\mobile`):

```powershell
npm run typecheck
npx expo-doctor
```

## Acceptance test on the phone

1. Sign in with an existing Supabase test user.
2. Confirm account and category lists load.
3. Add a small test expense and verify it appears in the web app.
4. Add a test income from the web app and verify it appears after refreshing mobile.
5. Check budget and savings-goal views.
6. Test receipt camera permission and upload.
7. Test offline draft creation and retry only after checking that the transaction was not already saved.
8. Sign out and confirm protected screens are no longer accessible.

## Known verification boundary

A passing local test suite and successful Expo QR connection do not prove Android runtime success. Real-device tests, Supabase connectivity, camera/storage permission behaviour, and a production APK/EAS build must be confirmed on the user's device and account. Do not mark Phase 7 production-ready until these pass.
