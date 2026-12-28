# SmartSpend AI — System Architecture

> **Architecture status:** Source-inspected on 2026-12-27. This document describes the archive's
> current implementation first; proposed future-state components are explicitly labelled.
> It is not a production certification.

## 1. Current system at a glance

SmartSpend AI is currently a **modular monolith with a shared web application delivered
inside a Capacitor Android shell**, backed by a FastAPI API and Supabase-managed
PostgreSQL/Auth/Storage. It is not currently a React Native application.

```text
                         ┌──────────────────────────┐
                         │        User               │
                         └────────────┬─────────────┘
                                      │
                   ┌──────────────────┴──────────────────┐
                   │                                     │
          ┌────────▼─────────┐                  ┌────────▼──────────┐
          │ Web browser      │                  │ Android app       │
          │ React + TS + Vite│                  │ Capacitor WebView │
          └────────┬─────────┘                  └────────┬──────────┘
                   └──────────────────┬──────────────────┘
                                      │ HTTPS / REST
                             ┌────────▼─────────┐
                             │ FastAPI backend  │
                             │ auth / domain    │
                             │ API routers      │
                             └──────┬───────┬───┘
                                    │       │
                         ┌──────────▼─┐   ┌─▼──────────────────┐
                         │ Supabase   │   │ External services  │
                         │ Auth, DB,  │   │ Gemini / OCR tools │
                         │ Storage    │   │ Redis / Sentry     │
                         └────────────┘   └────────────────────┘
```

### Runtime boundaries observed

- `apps/web`: React 18, TypeScript, Vite, Supabase JS client and a custom fetch-based API client.
- `apps/mobile`: Capacitor 7 Android wrapper. `capacitor.config.ts` points `webDir` to
  `../web/dist`; the Android application embeds the web build.
- `apps/mobile/legacy-expo`: retained legacy/reference Expo files. It is not the active
  Android runtime and should not be confused with the Capacitor app.
- `backend`: FastAPI application. `backend/app/main.py` registers authentication,
  profile, account, category, transaction, reports, financial-module, AI, OCR/voice,
  and advanced-feature routers.
- `supabase/migrations`: versioned PostgreSQL schema, RLS, indexes, storage and later
  feature migrations.
- `apps/website`: static distribution/download website; it is separate from the
  authenticated web dashboard.

## 2. Current frontend architecture

### Actual source layout

```text
apps/web/src/
├── App.tsx                 # Main application shell, state, views and many UI components
├── main.tsx                # React entry point
├── index.css               # Global styles and design system
├── api/
│   ├── client.ts           # Supabase client, token refresh, REST calls and API types
│   └── client.test.ts
├── features/
│   └── AdvancedFeatures.tsx
├── App.test.tsx
├── setupTests.ts
└── vite-env.d.ts
```

**Important current limitation:** `App.tsx` is approximately 2,072 lines and contains the
application shell, state/data orchestration and multiple screen/workspace/form components.
The source tree does not currently contain the broad `pages/`, `hooks/`, `store/`,
`services/`, `components/` hierarchy described in some older planning material. Do not
assume those planned directories exist.

The API client centralizes the Supabase JS setup, receipt storage calls, token refresh,
fetch wrapper and domain TypeScript interfaces. This is a useful start, but API
transport, authentication/session handling and domain types are still concentrated in
one file.

## 3. Current backend architecture

### Actual source layout

```text
backend/app/
├── main.py                     # App creation, middleware, lifespan and router registration
├── db.py                       # Local SQLAlchemy/SQLite compatibility models and initialization
├── financial_modules.py        # Budgets, goals, recurring, receipts, notifications routes/schemas
├── phase6.py                   # Phase-specific feature routes
├── phase11.py                  # OCR/voice-related routes
├── user/profile.py
├── accounts/router.py
├── categories/router.py
├── transactions/
│   ├── router.py
│   ├── schemas.py
│   └── validation.py
├── reports/category_totals.py
├── auth/                       # register, login, session, reset, OAuth, token/security helpers
├── ai/                         # assistant, categorization, forecasting and AI routers
├── advanced/router.py
├── core/                       # config and operational middleware
├── integrations/supabase.py    # Supabase REST/auth integration boundary
└── utils/money.py
```

The backend is a **domain-grouped FastAPI modular monolith**, not a microservice system.
The routers generally contain request validation, orchestration and data-access calls.
`main.py` wires middleware and routers. Supabase is the primary hosted data path when
configured; the local SQLAlchemy/SQLite models support standalone development and
compatibility. These are two persistence paths and must remain explicitly understood.

### Backend strengths

- Domain-specific router packages for auth, accounts, categories, transactions and AI.
- Central configuration and operational middleware.
- Supabase integration isolated behind `app/integrations/supabase.py`.
- Pydantic request models and Decimal/minor-unit money conversion.
- Production startup checks, Redis-backed shared rate limiting option, readiness endpoint,
  request logging and optional Sentry integration.

### Backend architectural debt

- There is no consistently applied service/repository layer between route handlers and
  Supabase data access. Some routers combine validation, business rules and persistence.
- Several phase-level modules (`financial_modules.py`, `phase6.py`, `phase11.py`) group
  multiple domains by implementation phase rather than stable business capability.
- The local SQLAlchemy model path and Supabase REST path represent different persistence
  models; schema parity and supported operating modes need explicit automated tests.
- Multi-record financial operations must be atomic at the database boundary. A sequence
  of REST writes with compensating deletion is not equivalent to a database transaction.

## 4. Data and persistence architecture

- Hosted database: Supabase PostgreSQL.
- Authentication: Supabase Auth; backend validates user identity and uses user-scoped
  Supabase access for data operations.
- Authorization: PostgreSQL Row Level Security policies in migration files.
- Receipt files: private Supabase Storage bucket and storage policies.
- Schema evolution: SQL migrations under `supabase/migrations/`.
- Financial precision: hosted transaction amounts use integer minor units (`BIGINT`
  fields such as `amount_minor`) and Python conversion helpers. Avoid binary floating
  point for financial calculations.

The local SQLite/SQLAlchemy compatibility database is not the same schema as the
Supabase schema. Treat Supabase as authoritative in configured deployments. Do not
assume local SQLite behavior proves PostgreSQL/RLS behavior.

## 5. Mobile and distribution architecture

The active Android app is a Capacitor shell around the built web dashboard:

1. Build the web app from `apps/web`.
2. Capacitor uses `apps/web/dist` as its `webDir`.
3. `apps/mobile/android` contains the native Android wrapper.
4. `apps/website` hosts the public distribution/download page.

`apps/mobile/legacy-expo` is retained legacy material. It is not evidence that the active
mobile client is React Native/Expo. Native capability, offline behavior, secure storage,
push handling and Android lifecycle behavior require device-level testing.

## 6. Deployment and operations

The archive includes:
- Render backend deployment blueprint and Dockerfile.
- Vercel web configuration.
- GitHub Actions CI workflow.
- Redis-compatible rate limiting support.
- Sentry integration hooks.
- PostgreSQL backup/restore scripts and scheduled workflow.

These are deployment/operations foundations, not proof of a live production deployment.
Redis, Sentry, provider secrets, backup destinations, restore rehearsals, production
domains and hosted deployments require owner-side configuration and verification.

## 7. Security boundaries

- Never ship Supabase service-role credentials or backend secrets to browser/mobile builds.
- Keep actual `.env`, `.env.local` and provider credentials private.
- Enforce ownership in backend queries and PostgreSQL RLS; do not rely on client-side
  filtering.
- Keep AI/LLM output out of authoritative balance and ledger calculations. Deterministic
  backend calculations remain the source of truth.
- Validate receipt file size/type and use private storage with ownership policies.
- Review the actual JWT verification, refresh and storage flows before production release.

## 8. Target architecture (proposed, not yet implemented)

The next maintainability step should be a **modular monolith**, not premature microservices.

```text
apps/web/src/
├── app/                 # App shell, providers, route/tab composition
├── features/
│   ├── dashboard/
│   ├── transactions/
│   ├── accounts/
│   ├── budgets/
│   ├── goals/
│   ├── reports/
│   ├── assistant/
│   └── settings/
├── shared/
│   ├── api/             # transport, auth refresh, generated/shared API types
│   ├── components/
│   ├── hooks/
│   ├── utils/
│   └── types/
└── styles/

backend/app/
├── api/                 # router composition/versioning only
├── domains/
│   ├── transactions/    # schemas, router, service, repository
│   ├── accounts/
│   ├── budgets/
│   ├── goals/
│   ├── categories/
│   └── ...
├── integrations/        # Supabase, Gemini, OCR, Redis, Sentry adapters
├── core/                # config, auth dependencies, errors, logging
└── shared/              # money/date primitives
```

### Required boundaries

1. **Presentation:** React components render state and emit user actions; they do not own
   financial business rules.
2. **Application services:** orchestrate use cases and enforce business invariants.
3. **Repositories/adapters:** isolate Supabase/PostgreSQL access from use-case logic.
4. **Domain:** money, ledger, transfer, refund and budget rules are deterministic and
   independently testable.
5. **External AI:** produces suggestions/explanations only; it cannot mutate balances
   without validated application commands.
6. **Database transactions:** paired transfer rows and other multi-row ledger changes
   must be committed atomically (e.g. a reviewed PostgreSQL function/RPC or direct
   transaction-capable database connection).
7. **Contracts:** maintain one documented API contract and test web/mobile clients
   against it.

## 9. Architecture acceptance gates

Do not call the target architecture complete until the following evidence exists:

- [ ] Frontend app shell is separated from feature-level screens and domain logic.
- [ ] Backend route handlers delegate use cases to services.
- [ ] Data access is isolated behind repositories/adapters.
- [ ] Transfer/refund invariants are enforced atomically in PostgreSQL.
- [ ] Local and hosted persistence modes have explicit support policy and parity tests.
- [ ] API contract/schema checks prevent web/mobile drift.
- [ ] Migration tests run against PostgreSQL, including RLS and multi-user isolation.
- [ ] Web and Android critical flows have automated integration/E2E coverage.
- [ ] CI runs on the release commit; production operations have staging evidence.

## 10. Architecture decision summary

| Decision | Current state |
|---|---|
| Overall style | Modular monolith |
| Web | React + TypeScript + Vite |
| Android | Capacitor wrapper reusing web build |
| Backend | FastAPI modular monolith |
| Hosted persistence | Supabase PostgreSQL + RLS |
| Local persistence | SQLite/SQLAlchemy compatibility path |
| AI/ML | Backend-integrated capabilities; provider calls remain external |
| Deployment | Render/Vercel/Supabase foundations; live release not certified |
| Microservices | Not currently used and not recommended as the next step |
