# Frontend Quality Remediation (Phase 13)

## Changes in this update
- Made `@typescript-eslint/no-explicit-any` an explicit ESLint error in `apps/web/eslint.config.js`.
- Reviewed the web TypeScript source files for explicit `any`, `@ts-ignore`, and file-level ESLint suppressions. No matches were found in `apps/web/src` at the time of review.
- Preserved the existing frontend source, package manifest, lockfile, and all three `.env` files.

## Verification status
The supplied environment did not permit a complete frontend toolchain run. `npm ci --prefer-offline --no-audit --no-fund` timed out before dependencies were installed. The available Node runtime was v22.16.0, below the project's declared requirement (`>=22.22.2 <23 || >=24.15.0`). A global `tsc` invocation could not run meaningfully because the interrupted install left incomplete type-definition folders.

Therefore, this update does **not** claim that ESLint, TypeScript, Vitest, or the production build passed. Re-run the commands below on the project's supported Node version (the user's previously reported Node 24.24.0 meets the declared requirement):

```powershell
cd apps/web
npm ci
npm run lint
npm run typecheck
npm test
npm run build
```

If `npm run lint` reports errors, fix those exact diagnostics rather than suppressing rules or excluding source files.
