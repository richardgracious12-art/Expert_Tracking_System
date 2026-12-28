# SmartSpend AI Mobile (Phase 7)

React Native + Expo companion app for the existing SmartSpend FastAPI/Supabase backend.

## Included
- Supabase email/password sign-in and account creation, with session storage in Expo SecureStore.
- Mobile overview with account balances, current-month income/expenses, recent activity and savings goal progress.
- Transaction history.
- Add income and expense transactions using the existing authenticated API.
- Budget progress, account balances, savings goals and financial notifications.
- Pull-to-refresh and sign out.

## Configure
1. Copy `.env.example` to `.env` in this folder.
2. Set `EXPO_PUBLIC_SUPABASE_URL` and `EXPO_PUBLIC_SUPABASE_ANON_KEY` to the same Supabase project values used by the web app. Use only the publishable/anon key, never a service-role/secret key.
3. Set `EXPO_PUBLIC_API_URL`:
   - Android emulator: `http://10.0.2.2:8000`
   - Physical Android phone: `http://YOUR_LAPTOP_LAN_IP:8000` (same Wi-Fi as the laptop)
   - iOS simulator: `http://localhost:8000`
4. The backend must be running and reachable from the device.

## Run
```bash
npm install
npx expo start
```
Scan the QR code with Expo Go on a physical phone, or press `a` to launch an Android emulator. Use `npx expo start --clear` after changing environment variables.

## Network note
For a physical phone, start FastAPI with `python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`. Find the laptop's IPv4 address with `ipconfig` and use that address in `EXPO_PUBLIC_API_URL`. Allow Python through Windows Defender Firewall on the private network if prompted. Do not expose the development API to the public internet.
