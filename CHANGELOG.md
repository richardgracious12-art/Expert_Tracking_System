## 2026-12-27 — Architecture modularity refinement

- Extracted dashboard analytics and chart presentation into `features/dashboard/DashboardInsights.tsx`.
- Extracted the personal financial assistant and message formatter into `features/assistant/PersonalFinancialAssistant.tsx`.
- Preserved the existing atomic account-transfer RPC implementation.
- Backend regression suite: 163 passed, 10 skipped. Frontend build/typecheck and E2E remain pending on a supported Node.js version.

# SmartSpend AI - Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased] - Phase 0 Complete

### Added
- Project overview and vision documentation
- Complete Software Requirements Specification (187 requirements)
- Requirement Traceability Matrix mapping all requirements to phases
- System Architecture document with component diagrams, API design, data flows
- Database Design with full PostgreSQL schema, RLS policies, indexes, functions, views
- Development Roadmap with 14 phases, timelines, exit criteria, risk register
- UI/UX Guidelines with design system, component standards, screen designs
- Testing Documentation with strategy, test cases, coverage targets
- Security Documentation with threat model, RLS, AI security, compliance

### Phase Status
- Phase 0: Discovery & Planning - **COMPLETE**
- Phase 1: UI/UX Design - NOT STARTED
- Phase 2: Project Foundation - NOT STARTED
- Phase 3: Database & Authentication - NOT STARTED
- Phase 4: Core Financial Operations - NOT STARTED
- Phase 5: Web MVP, Budgets & Dashboard - NOT STARTED
- Phase 6: Reports, Imports & Recurring Payments - NOT STARTED
- Phase 7: Mobile Application - NOT STARTED
- Phase 8: ML Transaction Categorization - NOT STARTED
- Phase 9: ML Forecasting & Anomaly Detection - NOT STARTED
- Phase 10: AI Financial Assistant - NOT STARTED
- Phase 11: OCR & Voice Features - NOT STARTED
- Phase 12: Advanced Features - NOT STARTED
- Phase 13: Testing, Security & Deployment - NOT STARTED
- Phase 14: Portfolio & Final Improvements - NOT STARTED

---

## Version History Template

### [X.Y.Z] - YYYY-MM-DD - Phase N: Phase Name

#### Added
- Feature descriptions

#### Changed
- Modifications to existing features

#### Fixed
- Bug fixes

#### Security
- Security improvements

#### Performance
- Performance improvements

#### Documentation
- Documentation updates

#### Tests
- Test additions/improvements

---

## Release Checklist (Per Phase)

Before marking a phase complete and creating a release tag:

- [ ] All phase exit criteria verified
- [ ] All tests passing (unit, integration, API, security, ML)
- [ ] Documentation updated (this changelog, API docs, README)
- [ ] Traceability matrix updated with VERIFIED status
- [ ] No critical/high security issues
- [ ] Performance targets met
- [ ] Code review completed
- [ ] Deployment to staging verified
- [ ] Stakeholder approval received

---

## Release Tags

| Version | Phase | Date | Status |
|---------|-------|------|--------|
| v0.1.0 | Phase 0 | TBD | Planning |
| v0.2.0 | Phase 1 | TBD | Pending |
| v0.3.0 | Phase 2 | TBD | Pending |
| v0.4.0 | Phase 3 | TBD | Pending |
| v0.5.0 | Phase 4 | TBD | Pending |
| v0.6.0 | Phase 5 (MVP) | TBD | Pending |
| v0.7.0 | Phase 6 | TBD | Pending |
| v0.8.0 | Phase 7 | TBD | Pending |
| v0.9.0 | Phase 8 | TBD | Pending |
| v0.10.0 | Phase 9 | TBD | Pending |
| v0.11.0 | Phase 10 | TBD | Pending |
| v0.12.0 | Phase 11 | TBD | Pending |
| v0.13.0 | Phase 12 | TBD | Pending |
| v1.0.0 | Phase 13 (Production) | TBD | Pending |
| v1.1.0 | Phase 14 (Portfolio) | TBD | Pending |

---

## Contributing to Changelog

When completing a phase:
1. Add entries under "Added", "Changed", "Fixed", "Security", "Performance", "Documentation", "Tests"
2. Use imperative mood: "Add feature" not "Added feature"
3. Reference requirement IDs from traceability matrix (e.g., FR-TXN-01)
4. Include breaking changes prominently
5. Update version number per semver
## 2026-12-21 — Financial modules implementation
- Added Supabase-RLS-backed APIs for budgets, savings goals, recurring payments, receipt metadata, and notifications.
- Added API client methods for the five modules.
- Added validation and route-registration tests; backend suite reports 5 passed and 10 legacy-architecture skips.
- Documented receipt Storage/OCR and automatic notification generation as remaining integrations.

## 2026-12-23 — Phase 6
- Added authenticated financial report summary, transaction CSV import/export and Reports & Import workspace.
- Added CSV validation, duplicate skipping and user ownership checks.
- Reused existing recurring payment and notification workflows; documented automatic posting limitation.

## Phase 8 — ML-Based Transaction Categorization

- Added authenticated AI category prediction using TF-IDF and Logistic Regression.
- Added user-scoped learning from categorised transaction history and optional category-correction feedback.
- Integrated AI category suggestions into web and mobile transaction creation.
- Added Supabase feedback-table migration and Phase 8 tests/documentation.


## Phase 12 — Advanced Features and Polish (2026-12-24)
- Added authenticated advanced finance APIs, web Advanced Tools workspace, shared-expense schema/RLS migration, currency conversion, notification preferences and explainability contract.
- Added Phase 12 implementation and setup/testing reports.
- Notification delivery and model-specific SHAP remain integration/verification work; see Phase 12 report.

## Phase 13 — Testing, Security and Deployment

- Added production Docker hardening, Render/Vercel deployment configuration, health/readiness endpoints and production CORS/startup validation.
- Expanded GitHub Actions to validate backend, web, mobile TypeScript and dependency audits.
- Added the Phase 13 implementation report and production release runbook.
- Public deployment and live production acceptance remain pending owner-managed provider setup and verification.


## Phase 13 follow-up — operational hardening
- Added configurable API rate limiting and request ID/duration logging.
- Added optional Sentry error-monitoring initialization.
- Added PostgreSQL backup and guarded staging restore utilities.
- Added an HTTP load/latency probe and operational guide.
- Added rate-limit tests; backend result in this workspace: 45 passed, 10 skipped; 62% statement coverage.
- Cloud deployment, managed backups/PITR, full web/mobile checks and production acceptance remain owner-operated release gates.


## Phase 13 hardening update
- Added shared Redis/Lua rate limiting for production and fail-closed readiness checks.
- Hardened request ID handling and metadata-only request logging.
- Expanded load probe with P90/P95/P99 and authenticated staging support.
- Added encrypted PostgreSQL backup, guarded staging restore and scheduled offsite backup workflow.
- Expanded Phase 13 operational tests and clarified remaining production acceptance gates.


## 2026-12-27 — Architecture audit

- Corrected `SYSTEM_ARCHITECTURE.md` to reflect the actual React/Vite web app, Capacitor Android wrapper, FastAPI modular monolith, and Supabase persistence model.
- Added `ARCHITECTURE_AUDIT_AND_IMPROVEMENT_REPORT_2026-12-27.md` with source-based findings, risks, score, and a staged refactoring plan.
- No application source, migrations, dependencies, runtime configuration, or environment files changed.
## 2026-12-27 — Architecture hardening
- Added a Supabase PostgreSQL RPC for atomic account transfers; both ledger legs and reciprocal references are committed together.
- Added RPC support to the request-scoped Supabase REST client and routed production transfer creation through it.
- Added regression coverage for the atomic RPC path.
- See `ARCHITECTURE_AUDIT_AND_IMPROVEMENT_REPORT_2026-12-27.md` for score, evidence, deployment order, and remaining work.
