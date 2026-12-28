# SmartSpend AI UI refresh

## What changed
- Reworked `apps/web/src/index.css` with the charcoal/electric-blue/mint-green design tokens, responsive fintech dashboard styling, dark account cards, dark authentication surfaces, table styling, hover elevation, and entrance motion.
- Improved the Transactions workspace with transaction-type filtering (all, income, expense, transfer), newest-first ordering, and retained existing search/edit/delete flows.
- Improved the Accounts workspace with a combined-balance portfolio header, consistent dark account cards, and clear account metadata. Existing add/edit/archive actions remain wired to the existing API.
- Rebuilt the public website styling in `apps/website/src/style.css` with a black page backdrop and a distinct premium product/marketing layout. It is intentionally not a copy of the application dashboard.
- Added an in-site dashboard launcher iframe, close/Escape behavior, and scroll locking. The public website build now builds `apps/web`, copies that production bundle into `apps/website/public/app/`, then builds the marketing website. The iframe opens the bundled real app at `/app/`.
- Preserved the APK download section and improved its release-status messaging.
- Updated the Capacitor splash background to match the new app palette.

## Dashboard embedding configuration
The public website and dashboard are separate Vite applications. Before publishing, configure `apps/website/public/site-config.js`:
- `dashboardUrl`: the deployed URL of the `apps/web` application, or `/app` if your hosting/reverse-proxy maps `/app` to the web app build.
- `embedDashboard`: keep `true` to open the dashboard inside the website overlay. Set `false` to make the button navigate directly to the dashboard URL in the browser.

For cross-origin iframe embedding, the dashboard host must permit framing from the public website origin. If its Content-Security-Policy `frame-ancestors` or `X-Frame-Options` blocks embedding, use `embedDashboard:false` or configure the host to allow the website origin. Authentication is handled by the dashboard itself; the marketing site does not share or proxy credentials.

## APK publishing
Place the final tested/signed APK at:
`apps/website/public/downloads/smartspend-ai.apk`

The website checks for that file and displays whether a release is present. No APK was fabricated or included by this UI-only refresh.

## Verification
- `apps/web`: `npm run typecheck` passed in the editing environment.
- Build/test execution could not be completed in the Linux editing environment because the ZIP contains Windows-native `node_modules` binaries (Rolldown/Rollup optional native bindings). Run `npm ci` using the project's supported Node version on Windows, then run `npm run typecheck`, `npm test`, and `npm run build` in `apps/web`; then run `npm ci` and `npm run build` in `apps/website` to produce the combined website with the embedded dashboard.
- `apps/website` build has the same OS-specific optional Rollup native-binding limitation in this environment.
