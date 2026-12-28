# SmartSpend AI — Dashboard category chart redesign

Updated the web dashboard's **Spending by category** card in `apps/web/src/App.tsx` and `apps/web/src/index.css`.

## Visual changes
- Premium deep-navy gradient card with subtle violet/cyan ambient lighting and a refined border.
- Curated violet, cyan, emerald, amber, rose, and blue chart palette.
- Larger donut with a dark inset centre, clearer total-spend typography, and a restrained entrance animation.
- Category legend now includes amount and percentage, with luminous color markers.
- Responsive sizing and reduced-motion support.

## Data and behavior
- The chart continues to use the existing selected-period transaction data and category associations.
- Category amounts remain data-driven; refunds are subtracted from the matching category.
- No API, database, authentication, or other dashboard modules were changed.

## Validation note
- `App.tsx` passed a TypeScript transpile/syntax check.
- Full build/typecheck could not be confirmed in this environment: the supplied archive's dependency tree did not resolve cleanly, and its web package requires Node `>=22.22.2 <23` or `>=24.15.0` while this environment has Node `22.16.0`. The typecheck also reported existing Supabase/testing-library type-resolution errors outside the chart changes.
