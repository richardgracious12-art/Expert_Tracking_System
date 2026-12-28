# SmartSpend AI - Development Roadmap

## Overview
This roadmap follows the strict Waterfall methodology. Each phase must be 100% complete with all exit criteria verified before moving to the next phase. No parallel development across phases.

---

## Phase 0: Discovery and Planning (Current Phase)

### Goal
Define the complete project scope, requirements, architecture, and development plan before any implementation begins.

### Deliverables
- [x] PROJECT_OVERVIEW.md - Project vision, scope, tech stack, success criteria
- [x] SOFTWARE_REQUIREMENTS_SPECIFICATION.md - Complete functional & non-functional requirements
- [x] REQUIREMENT_TRACEABILITY_MATRIX.md - All requirements mapped to phases, implementation, tests, status
- [x] SYSTEM_ARCHITECTURE.md - High-level and component architecture, API design, data flows, deployment
- [x] DATABASE_DESIGN.md - Complete PostgreSQL schema with RLS, indexes, functions, views, seed data
- [x] DEVELOPMENT_ROADMAP.md - This document (phase-by-phase plan)
- [ ] UI_UX_GUIDELINES.md - Design system, color palette, typography, component standards (Phase 1)
- [ ] API_DOCUMENTATION.md - OpenAPI spec (evolves through phases)
- [ ] TESTING_DOCUMENTATION.md - Test strategy, test cases per phase
- [ ] CHANGELOG.md - Version history
- [ ] SECURITY_DOCUMENTATION.md - Security architecture, threat model
- [ ] DEPLOYMENT_GUIDE.md - Deployment procedures

### Phase 0 Exit Criteria
- [x] Can explain the product in one minute
- [x] MVP and future features clearly separated
- [x] Transaction types and calculation rules defined
- [x] All 187 requirements extracted and traced
- [x] Architecture documented and reviewed
- [x] Database schema designed with RLS
- [x] Technology stack confirmed
- [x] Risk analysis completed
- [ ] Stakeholder approval to proceed to Phase 1

### Phase 0 Risks Identified
| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Scope creep during implementation | High | High | Strict phase gates, change control process |
| ML model performance below expectations | Medium | Medium | Baseline first, evaluate before integrating |
| OCR accuracy insufficient for production | Medium | High | Evaluate multiple engines, require user confirmation |
| Supabase RLS complexity | Medium | Low | Thorough testing with multiple users in Phase 3 |
| Cross-platform type sharing complexity | Low | Medium | Shared types package, code generation from OpenAPI |
| LLM API cost/latency | Medium | Medium | Fallback responses, caching, configurable provider |

---

## Phase 1: UI/UX Design

### Goal
Design the complete visual direction and user experience before detailed coding.

### Tasks (in order)
1. Create Figma file and define design system (colors, typography, spacing, forms, buttons, chart styles)
2. Design landing, sign-in, sign-up, and onboarding screens
3. Design dashboard, transactions, add/edit transaction, budgets, analytics, goals, settings
4. Plan responsive desktop/tablet/mobile-web layouts
5. Wireframe mobile home, quick-add, receipt capture, notifications
6. Check contrast, labels, focus states, accessibility (WCAG AA)

### Deliverables
- Figma screens and design system
- Clickable main-flow prototype
- Responsive layout plan
- UI_UX_GUIDELINES.md document

### Phase 1 Exit Criteria
- [ ] Main screens reviewed and approved
- [ ] Navigation is understandable
- [ ] Web and mobile layouts planned
- [ ] Design system documented with tokens (colors, spacing, typography)
- [ ] Component library specification complete
- [ ] Accessibility audit passed (WCAG AA)

### Dependencies
- Requires: Phase 0 complete
- Blocks: Phase 2 (needs design specs for implementation)

---

## Phase 2: Project Foundation

### Goal
Create a clean, repeatable codebase with development environment.

### Tasks (in order)
1. Create GitHub repository `SmartSpend-AI`, README, .gitignore
2. Set up `apps/web` with Vite, React 18, TypeScript, Tailwind CSS
3. Set up FastAPI backend with Python virtual environment
4. Add formatting (Prettier, Black), linting (ESLint, Ruff), basic test config (Vitest, Pytest)
5. Create `.env.example`; keep actual keys out of Git
6. Add API health endpoint and connect frontend to it
6. Document local setup in README

### Deliverables
- Running web shell (Vite dev server)
- Running FastAPI service (uvicorn)
- Repository structure and setup notes
- CI/CD pipeline skeleton (GitHub Actions)

### Phase 2 Exit Criteria
- [ ] Fresh clone runs using documented instructions
- [ ] Frontend can call backend health endpoint
- [ ] No secrets committed
- [ ] Linting and type-checking pass
- [ ] Basic test suite runs
- [ ] GitHub Actions CI configured

### Repository Structure
```
SmartSpend-AI/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── deploy.yml
├── apps/
│   └── web/                    # React + Vite + TypeScript
│       ├── src/
│       ├── package.json
│       ├── tsconfig.json
│       ├── vite.config.ts
│       ├── tailwind.config.js
│       └── .env.example
├── mobile/                     # React Native + Expo (Phase 7)
├── backend/                    # FastAPI + Python
│   ├── app/
│   ├── tests/
│   ├── alembic/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── supabase/                   # Database migrations
│   └── migrations/
├── ml/                         # ML notebooks and models (Phase 8+)
├── docs/                       # Documentation
├── PROJECT_OVERVIEW.md
├── SOFTWARE_REQUIREMENTS_SPECIFICATION.md
├── REQUIREMENT_TRACEABILITY_MATRIX.md
├── SYSTEM_ARCHITECTURE.md
├── DATABASE_DESIGN.md
├── DEVELOPMENT_ROADMAP.md
├── UI_UX_GUIDELINES.md         # Phase 1
├── API_DOCUMENTATION.md        # Evolves
├── TESTING_DOCUMENTATION.md
├── CHANGELOG.md
├── SECURITY_DOCUMENTATION.md
├── DEPLOYMENT_GUIDE.md
├── README.md
└── .gitignore
```

### Dependencies
- Requires: Phase 1 complete (design specs)
- Blocks: Phase 3 (needs running backend for DB setup)

---

## Phase 3: Database, Authentication and Access Control

### Goal
Build the secure foundation with PostgreSQL, Supabase Auth, and Row Level Security.

### Tasks (in order)
1. Create Supabase project (dev, staging, prod)
2. Create PostgreSQL schema via migrations (all tables from DATABASE_DESIGN.md)
3. Create profiles, accounts, categories, transactions, budgets, goals, recurring_payments, receipts, notifications tables
4. Add UUID keys, foreign keys, constraints, indexes, timestamps
5. Configure Supabase Auth (email/password, optional Google OAuth)
6. Verify access tokens in FastAPI middleware
7. Implement RLS for all user-owned tables
8. Test with two users to prove data isolation
9. Create migrations and seed starter categories

### Deliverables
- Database schema and migrations (in supabase/migrations/)
- Working authentication (signup, login, logout, session refresh)
- Authenticated API dependency (FastAPI `get_current_user`)
- RLS test results proving isolation

### Phase 3 Exit Criteria
- [ ] User A cannot read or change User B's records (proven by tests)
- [ ] Invalid/expired sessions are rejected
- [ ] Schema changes are repeatable via migrations
- [ ] All 9 user-owned tables have RLS enabled and tested
- [ ] Auth flow works end-to-end (web frontend → FastAPI → Supabase)
- [ ] Token refresh works seamlessly

### Key Security Tests
```python
# tests/security/rls_test.py
def test_user_isolation_transactions():
    # User 1 creates transaction
    # User 2 queries transactions -> should see 0 results
    # User 2 tries to update User 1's transaction -> 403/404
    
def test_user_isolation_all_tables():
    # Repeat for accounts, categories, budgets, goals, etc.
    
def test_expired_token_rejected():
    # Use expired JWT -> 401
    
def test_invalid_token_rejected():
    # Tampered JWT -> 401
```

### Dependencies
- Requires: Phase 2 complete (running backend, CI)
- Blocks: Phase 4 (needs authenticated API and database)

---

## Phase 4: Core Financial Operations

### Goal
Make the product useful with complete transaction management before AI features.

### Tasks (in order)
1. Implement transaction CRUD APIs (create, read, update, delete, list)
2. Support income, expense, transfer, refund with defined rules
3. Implement accounts and payment-method labels
4. Implement default and custom categories
5. Build transaction forms, list, search, sorting, filters
6. Validate amount, date, currency, required fields
7. Add pagination and loading/empty/error states
8. Test refunds, transfers, and date boundaries

### Deliverables
- Working transaction management API + UI
- Accounts and categories management
- Financial calculation tests (unit + integration)

### Phase 4 Exit Criteria
- [ ] Users can manage only their own records (RLS verified)
- [ ] Transfers are not counted twice as income/expense
- [ ] Amounts and dates are consistent (decimal-safe)
- [ ] All FR-TXN-* requirements implemented and tested
- [ ] All FR-ACC-* and FR-CAT-* requirements implemented
- [ ] NFR-TEST-01 (unit tests for calculations) passing

### Key Financial Rules to Implement
```python
# backend/services/transaction_service.py

def create_transfer(user_id, from_account, to_account, amount, date, description):
    # Create TWO transfer transactions:
    # 1. Outgoing from from_account (type=transfer)
    # 2. Incoming to to_account (type=transfer)
    # Link via transfer_pair_id
    # Neither counts as income/expense in summaries

def create_refund(user_id, original_expense_id, amount, date, description):
    # Create refund transaction (type=refund)
    # Link via refund_original_id
    # Adjust category totals: subtract from original category
    
def calculate_net_cash_flow(transactions):
    # Income - Expense only (exclude transfers, refunds)
    
def calculate_category_totals(transactions):
    # Expense transactions grouped by category
    # Refunds subtract from their original category
```

### Dependencies
- Requires: Phase 3 complete (auth, DB, RLS)
- Blocks: Phase 5 (needs transactions for dashboard/budgets)

---

## Phase 5: Budgets, Goals and Dashboard (WEB MVP)

### Goal
Deliver the first complete web experience - a functional expense tracking system.

### Tasks (in order)
1. Implement selected-period income, expense, net cash-flow summaries
2. Build dashboard cards, category charts, recent transactions
3. Implement overall and category budgets
4. Calculate spent, remaining, percentage used
5. Add configurable budget warning thresholds
6. Implement savings goals and required contribution calculations
7. Build responsive analytics and goals screens
8. Verify chart totals against source transactions

### Deliverables
- Functional web MVP
- Budget and goal workflows
- Dashboard and basic analytics

### Phase 5 Exit Criteria
- [ ] User can sign in, record transactions and see accurate summaries
- [ ] Budget figures match transactions exactly
- [ ] Web app works on desktop and mobile-sized browser screens
- [ ] All FR-DASH-*, FR-BUD-*, FR-GOAL-* requirements implemented
- [ ] Charts traceable to source transactions (FR-RPT-08)
- [ ] Responsive design verified (NFR-USE-01)
- [ ] Empty states, loading states, error states present (NFR-USE-03)

### MVP Feature Checklist
- [ ] Sign up / Sign in / Sign out
- [ ] Create accounts (cash, bank, card, wallet)
- [ ] Create categories (use defaults + custom)
- [ ] Add income transactions
- [ ] Add expense transactions
- [ ] Add transfers between accounts
- [ ] Add refunds
- [ ] View transaction list with search/filter/sort/pagination
- [ ] Dashboard: income/expense/net cards
- [ ] Dashboard: category pie chart
- [ ] Dashboard: income vs expense trend
- [ ] Dashboard: recent transactions
- [ ] Budget: overall monthly budget
- [ ] Budget: category budgets
- [ ] Budget: progress bars with warnings
- [ ] Goals: create savings goal
- [ ] Goals: progress tracking
- [ ] Goals: required contribution calculation
- [ ] Date range selector (week/month/quarter/year/custom)
- [ ] Responsive: desktop, tablet, mobile

### Dependencies
- Requires: Phase 4 complete (core transactions)
- Blocks: Phase 6 (needs dashboard foundation for reports)

---

## Phase 6: Reports, Imports and Recurring Payments

### Goal
Reduce manual work and improve insight with reporting and automation.

### Tasks (in order)
1. Build date/category/account filters and period comparisons
2. Add CSV export for transactions and reports
3. Define CSV import template and build preview-before-import
4. Detect likely duplicate rows and let users review them
5. Detect likely recurring payments from merchant/amount/date patterns
6. Let users confirm, edit or dismiss recurring suggestions
7. Add monthly summary report

### Deliverables
- Reports and exports
- CSV import preview/confirmation
- Recurring payment module

### Phase 6 Exit Criteria
- [ ] Imports do not silently create unreviewed duplicates
- [ ] Users can correct imported rows before confirming
- [ ] Report totals match dashboard totals exactly
- [ ] All FR-RPT-*, FR-IMP-*, FR-REC-* requirements implemented
- [ ] CSV import handles: valid, invalid, duplicate, malformed files
- [ ] Recurring detection accuracy documented

### Dependencies
- Requires: Phase 5 complete (dashboard, budgets, goals)
- Blocks: Phase 7 (mobile needs same backend APIs)

---

## Phase 7: Mobile Application

**Implementation note (2026-12-23):** Expo mobile source added under `apps/mobile/`. See `PHASE_7_IMPLEMENTATION_REPORT.md`; live device, Supabase, Android build and cross-client acceptance gates remain pending.

### Goal
Build the everyday companion on the same backend.

### Tasks (in order)
1. Create React Native + Expo + TypeScript app
2. Implement sign-in and secure session handling
3. Connect to existing FastAPI endpoints (reuse types)
4. Build mobile home summary and quick-add transaction
5. Add recent categories, date/amount input and validation
6. Add transaction history and budget progress
7. Add camera/receipt upload entry point
8. Test Android permissions, network failure and small screens

### Deliverables
- Installable Android test build (APK/AAB)
- Quick expense entry (< 10 seconds)
- Shared web/mobile data (same backend)

### Phase 7 Exit Criteria
- [ ] A mobile transaction appears on web and vice versa
- [ ] Mobile uses same backend and access rules (RLS)
- [ ] Expense entry works on a real device
- [ ] All FR-MOB-* requirements implemented
- [ ] NFR-TEST-05 (mobile tests) passing
- [ ] Offline draft handling (graceful degradation)

### Code Sharing Strategy
```
shared/
├── types/           # TypeScript types generated from OpenAPI
├── api/             # API client (axios/fetch wrapper)
├── utils/           # money.ts, date.ts, validation.ts
└── constants/       # enums, config
```

### Dependencies
- Requires: Phase 6 complete (all backend APIs stable)
- Blocks: Phase 8 (mobile can use ML categorization later)

---

## Phase 8: ML Model 1 - Automatic Categorization

### Goal
Add a measurable, correctable ML feature for transaction categorization.

### Tasks (in order)
1. Define categories and prepare labeled transaction-description dataset
2. Document dataset source and permission; protect personal records
3. Clean descriptions and preprocess text
4. Create train/validation/test split
5. Train TF-IDF + Logistic Regression baseline
6. Compare at least one alternative classifier (e.g., Naive Bayes, SVM)
7. Evaluate macro-F1, precision/recall and confusion matrix
8. Save preprocessing and model pipeline together
9. Expose prediction endpoint with confidence threshold
10. Allow user corrections; collect feedback with consent

### Deliverables
- Dataset notes and notebook (ml/categorization/)
- Evaluated model/report with metrics
- FastAPI prediction endpoint
- User-correctable category suggestion in UI

### Phase 8 Exit Criteria
- [ ] Model is compared with a baseline (not just single accuracy number)
- [ ] Low confidence asks for confirmation (threshold documented)
- [ ] Production model is not silently retrained from user edits
- [ ] All FR-ML-CAT-* requirements implemented
- [ ] NFR-TEST-07 (ML metrics) documented
- [ ] Macro-F1 > 0.80 on test set (target)
- [ ] Inference latency < 50ms

### ML Pipeline Structure
```
ml/categorization/
├── data/
│   ├── raw/
│   ├── processed/
│   └── splits/
├── preprocessing.py      # Clean, normalize, TF-IDF
├── train_baseline.py     # Logistic Regression
├── compare_models.py     # Alternative classifiers
├── evaluate.py           # Macro-F1, precision, recall, confusion matrix
├── save_pipeline.py      # joblib dump: preprocessor + model + metadata
├── predictor.py          # Load pipeline, predict with confidence
└── DATASET.md            # Source, size, license, preprocessing steps
```

### Model Metadata (saved with pipeline)
```json
{
  "model_version": "1.0.0",
  "trained_date": "2024-01-15",
  "train_samples": 10000,
  "test_macro_f1": 0.87,
  "test_per_class_f1": {...},
  "confidence_threshold": 0.75,
  "categories": [...],
  "preprocessing_hash": "sha256...",
  "notes": "Trained on anonymized public dataset + synthetic data"
}
```

### Dependencies
- Requires: Phase 4 complete (transaction categories defined)
- Blocks: Phase 11 (OCR uses categorization model)

---

## Phase 9: ML Models 2 & 3 - Forecasting and Anomaly Detection

### Goal
Predict only when data supports it; flag unusual activity for review.

### Tasks (in order)
1. Create daily/weekly/monthly spending features
2. Build a simple forecast baseline (moving average, seasonal naive)
3. Compare regression/time-series approaches with chronological validation
4. Report MAE/RMSE and define minimum-history requirements
5. Build rule-based anomaly flags, then compare Isolation Forest or LOF
6. Review false positives and tune thresholds
7. Explain alerts using comparisons with user's history
8. Display forecasts as estimates and anomaly flags as review prompts

### Deliverables
- Forecast model and evaluation
- Anomaly pipeline and evaluation
- Forecast and alert UI

### Phase 9 Exit Criteria
- [x] No time leakage in validation (chronological splits only)
- [x] Insufficient history produces clear unavailable state
- [x] Alerts never claim confirmed fraud (only "unusual for you")
- [ ] All FR-ML-FCST-* and FR-ML-ANOM-* requirements implemented
- [x] MAE/RMSE documented with an explicitly labelled illustrative planning range
- [ ] Anomaly precision/recall documented
- [x] Forecast horizon: 1-3 months ahead

### Forecasting Approach
```
ml/forecasting/
├── features.py           # Feature engineering (lag, rolling, calendar)
├── baseline.py           # Seasonal naive, moving average
├── models/               # Prophet, ARIMA, LightGBM, etc.
├── validation.py         # TimeSeriesSplit, expanding window
├── evaluate.py           # MAE, RMSE, MAPE per horizon
└── predictor.py          # Load model, predict with intervals
```

### Anomaly Detection Approach
```
ml/anomaly/
├── rules.py              # Rule-based: amount > 3σ, new merchant, frequency change
├── models/               # Isolation Forest, Local Outlier Factor
├── tune_thresholds.py    # Optimize for precision (minimize false alarms)
├── explain.py            # "This $150 at Amazon is 3x your typical $50"
└── predictor.py          # Score transactions, return anomaly flag + reason
```

### Dependencies
- Requires: Phase 8 complete (categorization pipeline patterns established)
- Blocks: Phase 10 (AI assistant uses forecasts/anomalies)

---

## Phase 10: AI Assistant and Recommendations

### Goal
Make insights conversational but grounded in verified data.

### Tasks (in order)
1. Define supported questions and data permissions
2. Create backend functions for totals, comparisons, top categories, trends
3. Integrate LLM through backend; never expose API keys in client
4. Pass verified calculated results to model for explanation
5. Show date range and evidence where useful
6. Test prompt injection and cross-user data boundaries
7. Build chat UI and insight cards
8. Add deterministic savings/budget recommendation rules
9. Label estimates and unsupported advice clearly

### Deliverables
- Grounded AI assistant
- Insight cards and recommendation engine
- Security and answer-quality tests

### Phase 10 Exit Criteria
- [ ] AI cannot access another user's data (security test)
- [ ] Numeric totals come from backend calculations, not LLM
- [ ] Core app works when LLM service is down (graceful degradation)
- [ ] All FR-AI-* requirements implemented
- [ ] NFR-SEC-09 (prompt injection protection) tested
- [ ] NFR-REL-05 (core works without AI) verified

### AI Assistant Architecture
```
backend/services/ai_assistant_service.py

class AIAssistant:
    def __init__(self):
        self.llm_client = LLMClient()  # Configurable provider
        self.calculators = {
            "monthly_spending": calculate_monthly_spending,
            "category_breakdown": calculate_category_breakdown,
            "top_merchants": calculate_top_merchants,
            "spending_trend": calculate_spending_trend,
            "budget_status": calculate_budget_status,
            "goal_progress": calculate_goal_progress,
            "forecast": get_forecast,
            "anomalies": get_anomalies,
        }
    
    async def answer(self, user_id, question, context):
        # 1. Parse intent -> determine required calculators
        # 2. Execute calculators (deterministic, verified)
        # 3. Build context with RESULTS (not raw data)
        # 4. Call LLM with system prompt + context + question
        # 5. Return formatted response with evidence citations
```

### Supported Question Types
- "How much did I spend on food last month?"
- "What's my biggest expense category?"
- "Am I on track for my vacation goal?"
- "Show me unusual transactions this month"
- "What's my forecast for next month?"
- "How can I save $200/month?"

### Dependencies
- Requires: Phase 9 complete (forecasting, anomaly data available)
- Blocks: Phase 12 (advanced features use AI)

---

## Phase 11: OCR Receipt Scanner and Voice Entry

### Goal
Automate drafts, not unreviewed financial writes.

### Tasks (in order)
1. Build receipt upload/camera capture with file validation
2. Preprocess images with OpenCV where useful
3. Integrate and compare EasyOCR, PaddleOCR or Tesseract
4. Extract candidate merchant, date, total, tax, items
5. Use categorization model to suggest a category
6. Show editable draft; require confirmation before saving
7. Optionally add speech-to-text expense draft
8. Measure field-level OCR accuracy and document limits

### Deliverables
- Receipt scanning flow
- Editable OCR draft
- Optional voice draft
- OCR evaluation report

### Phase 11 Exit Criteria
- [ ] User confirms details before saving (critical)
- [ ] Invalid files are rejected safely
- [ ] Manual entry remains available
- [ ] All FR-OCR-* requirements implemented
- [ ] NFR-TEST-07 (OCR field accuracy) documented
- [ ] Field-level accuracy: Merchant > 80%, Date > 85%, Total > 90%

### OCR Engine Evaluation
| Engine | Accuracy | Speed | Languages | License | Decision |
|--------|----------|-------|-----------|---------|----------|
| EasyOCR | High | Medium | 80+ | Apache 2.0 | Primary |
| PaddleOCR | High | Fast | 80+ | Apache 2.0 | Alternative |
| Tesseract | Medium | Fast | 100+ | Apache 2.0 | Fallback |

### Dependencies
- Requires: Phase 8 complete (categorization model for suggestions)
- Blocks: Phase 7 mobile camera integration (can be parallel)

---

## Phase 12: Advanced Features and Polish

### Goal
Add differentiators after the core is stable.

### Tasks (in order)
1. Implement transparent financial health indicator with documented formula
2. Build scenario simulator for hypothetical savings/spending changes
3. Add spending clustering only when sufficient data exists
4. Add shared expenses if useful for target audience
5. Add multi-currency support with explicit conversion source/date
6. Add push/email notifications with user controls
7. Add explainability details for selected ML outputs (SHAP)
8. Review onboarding, accessibility, performance and visual consistency

### Deliverables
- Advanced intelligence features
- Polished web/mobile experience
- Updated documentation

### Phase 12 Exit Criteria
- [ ] Each feature has a clear user benefit
- [ ] Scores and forecasts explain assumptions
- [ ] Privacy and core reliability are not weakened
- [ ] All FR-ADV-* requirements implemented
- [ ] NFR-USE-06 (professional appearance) verified
- [ ] Accessibility audit (WCAG AA) passed

### Financial Health Indicator Formula (Example)
```
Health Score = 
  0.30 * Budget Consistency (months on budget / total months)
+ 0.25 * Savings Rate (monthly savings / monthly income)
+ 0.20 * Spending Variability (inverse of coefficient of variation)
+ 0.15 * Goal Progress (weighted average of goal completion)
+ 0.10 * Emergency Fund Coverage (months of expenses saved)
Score: 0-100, labeled "Not a credit score - for awareness only"
```

### Dependencies
- Requires: Phases 5-11 complete (all core features stable)
- Blocks: Phase 13 (testing needs complete feature set)

---

## Phase 13: Testing, Security and Deployment

### Goal
Prepare a reliable public release.

### Tasks (in order)
1. Run unit, integration, API, frontend, mobile and end-to-end tests
2. Run RLS and authorization tests with multiple users
3. Test malformed imports, upload limits, network failures, AI timeouts
4. Measure API latency and optimize slow queries
5. Configure production environment variables and CORS
6. Deploy frontend (Vercel), FastAPI backend (Render/Docker), managed database (Supabase)
7. Use Docker for reproducible backend deployment
8. Set up CI, health checks, logs, backups and error monitoring
9. Prepare synthetic demo data and record a demo video

### Deliverables
- Production deployment
- Test/security report
- Demo video and screenshots

### Phase 13 Exit Criteria
- [ ] Main user journey works in production
- [ ] No known cross-user access issue remains
- [ ] Secrets and private data are not exposed
- [ ] Deployment steps are repeatable (documented)
- [ ] All NFR-TEST-* requirements passing
- [ ] NFR-SEC-* security requirements verified
- [ ] NFR-PERF-* performance targets met
- [ ] NFR-REL-* reliability requirements met
- [ ] CI/CD pipeline passes on every merge

### Test Coverage Targets
| Test Type | Target Coverage |
|-----------|-----------------|
| Unit (backend) | > 80% |
| Unit (frontend) | > 70% |
| API/Integration | All endpoints |
| RLS/Security | All user-owned tables |
| Mobile | Critical user flows |
| ML | All models evaluated |

### Deployment Checklist
- [ ] Vercel: Web frontend deployed, custom domain configured
- [ ] Render: FastAPI backend deployed with Docker, health checks
- [ ] Supabase: Production project, RLS verified, backups enabled
- [ ] Environment variables: All secrets in platform (not code)
- [ ] CORS: Configured for production domains only
- [ ] Monitoring: Sentry (errors), Vercel/Render (performance), Supabase (DB)
- [ ] Backups: Daily automated, point-in-time recovery tested
- [ ] Demo: Synthetic data seeded, demo video recorded

### Dependencies
- Requires: Phase 12 complete (all features implemented)
- Blocks: Phase 14 (portfolio needs deployed product)

---

## Phase 14: Portfolio and Final Improvements

### Goal
Turn the product into evidence of engineering ability.

### Tasks (in order)
1. Update README with problem, architecture, setup, screenshots, feature status
2. Publish architecture diagram, ER diagram, API documentation
3. Publish ML experiment reports with real metrics and limitations
4. Add release notes and known limitations
5. Write resume bullets using only completed work and measured results
6. Collect feedback from test users and prioritize fixes

### Deliverables
- Complete project documentation
- Portfolio-ready GitHub repository
- Measured resume description
- Next-release backlog

### Phase 14 Exit Criteria
- [ ] Another developer can understand and run the project
- [ ] Recruiters can see architecture and ML evidence
- [ ] Resume claims match the shipped product
- [ ] All documentation complete and accurate
- [ ] Demo video published
- [ ] Known limitations documented honestly

### Portfolio Checklist
- [ ] README: Problem, solution, architecture diagram, tech stack, setup, screenshots, demo link
- [ ] Architecture diagram (Mermaid or draw.io)
- [ ] ER diagram (dbdocs or Mermaid)
- [ ] API docs (OpenAPI/Swagger UI deployed)
- [ ] ML reports: Dataset, baseline, metrics, limitations for each model
- [ ] Demo video (2-3 min) showing web + mobile flows
- [ ] Screenshots: Dashboard, Transactions, Budgets, Goals, Reports, Mobile
- [ ] Resume entry with measured results (not aspirational)

### Dependencies
- Requires: Phase 13 complete (production deployment)
- Final phase

---

## Overall Timeline Estimate

| Phase | Duration | Cumulative |
|-------|----------|------------|
| 0: Discovery & Planning | 1 week | 1 week |
| 1: UI/UX Design | 2 weeks | 3 weeks |
| 2: Project Foundation | 1 week | 4 weeks |
| 3: Database & Auth | 2 weeks | 6 weeks |
| 4: Core Financial Operations | 3 weeks | 9 weeks |
| 5: Web MVP (Budgets, Dashboard) | 3 weeks | 12 weeks |
| 6: Reports, Imports, Recurring | 2 weeks | 14 weeks |
| 7: Mobile Application | 3 weeks | 17 weeks |
| 8: ML Categorization | 2 weeks | 19 weeks |
| 9: ML Forecasting & Anomaly | 2 weeks | 21 weeks |
| 10: AI Assistant | 2 weeks | 23 weeks |
| 11: OCR & Voice | 2 weeks | 25 weeks |
| 12: Advanced Features | 2 weeks | 27 weeks |
| 13: Testing, Security, Deploy | 3 weeks | 30 weeks |
| 14: Portfolio & Final | 1 week | 31 weeks |

**Total: ~31 weeks (7-8 months) for full implementation**

---

## Phase Gate Process

### Before Starting Each Phase
1. Review phase requirements and deliverables
2. Confirm previous phase exit criteria met
3. Update REQUIREMENT_TRACEABILITY_MATRIX.md with phase-specific items
4. Create detailed task breakdown in project board

### After Completing Each Phase
1. Run all phase-specific tests
2. Verify all exit criteria
3. Update documentation (CHANGELOG.md, API_DOCUMENTATION.md, etc.)
4. Update REQUIREMENT_TRACEABILITY_MATRIX.md statuses
5. Prepare phase completion report
6. **STOP and wait for approval** before next phase

### Phase Completion Report Template
```
## Phase X Completion Report

### Implemented
- Feature 1: [description, files]
- Feature 2: [description, files]

### Files Created
- path/to/file1.ts
- path/to/file2.py

### Files Modified
- path/to/existing.ts

### Features Completed
- FR-XXX-01: Verified
- FR-XXX-02: Verified

### Database Changes
- Migration: 20240101000001_description.sql

### Tests Performed
- Test case: Expected / Actual / Pass/Fail

### Test Results
- Unit: X passed, Y failed
- Integration: X passed
- Security: X passed

### Known Limitations
- Limitation 1: [description, workaround]

### Remaining Issues
- Issue 1: [description, severity]

### Phase Completion Checklist
- [ ] All exit criteria met
- [ ] Documentation updated
- [ ] Traceability matrix updated
- [ ] Ready for next phase
```

---

## Risk Register

| ID | Risk | Phase Impact | Probability | Impact | Mitigation |
|----|------|--------------|-------------|--------|------------|
| R1 | Supabase RLS complexity delays auth | 3 | Medium | High | Early prototype, dedicated RLS testing |
| R2 | ML categorization accuracy too low | 8 | Medium | Medium | Multiple algorithms, human-in-the-loop |
| R3 | OCR accuracy insufficient for receipts | 11 | High | Medium | Multiple engines, always require confirmation |
| R4 | LLM API costs exceed budget | 10, 13 | Medium | Medium | Fallback responses, caching, usage limits |
| R5 | Mobile/desktop feature parity gaps | 7 | Medium | Low | Shared API client, feature flags |
| R6 | Database migration conflicts | 3-14 | Low | High | Review migrations, staging validation |
| R7 | Performance issues at scale | 13 | Medium | Medium | Load testing, query optimization, caching |
| R8 | Scope creep from stakeholder requests | All | High | High | Strict phase gates, change control |

---

## Success Metrics (Final)

### Technical
- [ ] All 187 requirements traced and verified
- [ ] Zero critical/high security issues
- [ ] API P95 latency < 200ms
- [ ] Test coverage > 80% backend, > 70% frontend
- [ ] Zero RLS bypass vulnerabilities
- [ ] ML models evaluated with documented metrics

### Product
- [ ] End-to-end user journey works (signup → transaction → dashboard → budget → report)
- [ ] Web + mobile share same backend data
- [ ] AI assistant grounded in real calculations
- [ ] OCR creates editable drafts only
- [ ] Professional fintech appearance

### Portfolio
- [ ] GitHub repo with complete documentation
- [ ] Architecture + ER diagrams published
- [ ] ML reports with real metrics
- [ ] Demo video recorded
- [ ] Resume claims match shipped features

---

*This roadmap is the authoritative development sequence. Deviations require documented justification and approval.*

---

## Phase 6: Advanced Financial Management, Reports and Data Exchange

### Goal
Give users reliable financial reporting, safe transaction import/export, recurring-payment management and actionable historical insights.

### Delivered in this Phase 6 update
- [x] Authenticated, user-scoped financial summary endpoint with income, expense, net cash flow, category spending and monthly trend.
- [x] CSV transaction export for the signed-in user.
- [x] CSV transaction import with UTF-8 validation, file-size cap, required-column validation, account/category ownership checks, duplicate skipping and row-level error reporting.
- [x] Reports & Import workspace in the web application with date-range reporting, CSV import/export and browser print-to-PDF.
- [x] Reuse of the existing recurring-payment create/list/pause/resume/delete workflow and due/upcoming notification generation.
- [x] Reuse of existing in-app notification inbox and read-state actions.

### Phase 6 acceptance items still requiring environment verification
- [ ] Run backend and frontend automated tests on the target Windows environment.
- [ ] Verify report totals against known transactions for at least two date ranges.
- [ ] Import a small test CSV, verify duplicate skipping and invalid-row messages, then verify records persist after refresh.
- [ ] Export CSV and open it in Excel/LibreOffice; compare sample rows with the app.
- [ ] Verify recurring payment pause/resume and upcoming/due notifications using test dates.
- [ ] Verify User A cannot import/export/read User B's data.
- [ ] Confirm Supabase RLS and database constraints in the configured test project.

### Scope notes
- CSV is the supported import format in this phase. Excel workbooks are not directly imported; users can save an Excel sheet as CSV first.
- PDF reports are produced through the browser's print dialog ("Save as PDF"), not a server-side PDF renderer.
- Recurring payments support schedule management and reminder generation. Automatic posting of transactions is deliberately not enabled because the existing recurring-payment schema has no durable idempotency/processing ledger; adding automatic posting safely requires a migration and dedicated duplicate-generation tests.
- Insights are descriptive historical summaries, not machine-learning forecasts. ML categorization and forecasting remain later roadmap work.

## Phase 8 — ML-Based Transaction Categorization (implemented)

- TF-IDF + Logistic Regression category suggestion service.
- Shared authenticated FastAPI endpoints for web and mobile.
- User-specific labelled history and optional correction feedback.
- Apply `20261223190000_transaction_category_feedback.sql` before using persistent feedback.
- See `PHASE_8_IMPLEMENTATION_REPORT.md` and `PHASE_8_SETUP_AND_TESTING.md`.


### Phase 13 implementation status (source archive update)

Release automation and deployment configuration have been added. Production deployment, production Supabase backup/restore, public-domain acceptance, live two-user production security tests, measured P95 performance and demo recording are not marked complete until performed with the owner's provider accounts. See `PHASE_13_IMPLEMENTATION_REPORT.md` and `PHASE_13_RELEASE_RUNBOOK.md`.
