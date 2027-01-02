# SmartSpend AI - Software Requirements Specification (SRS)

## 1. Introduction

### 1.1 Purpose
This document specifies the functional and non-functional requirements for SmartSpend AI, a cross-platform personal finance management application with AI-powered financial intelligence.

### 1.2 Scope
SmartSpend AI consists of a web dashboard (React/TypeScript), mobile app (React Native/Expo), and shared backend (FastAPI/PostgreSQL) with ML capabilities for transaction categorization, forecasting, anomaly detection, and conversational AI assistance.

### 1.3 Definitions and Acronyms
- **RLS**: Row Level Security
- **MVP**: Minimum Viable Product
- **OCR**: Optical Character Recognition
- **LLM**: Large Language Model
- **RLS**: Row Level Security
- **MAE**: Mean Absolute Error
- **RMSE**: Root Mean Square Error
- **F1**: F1 Score (harmonic mean of precision and recall)

## 2. Functional Requirements

### 2.1 Authentication & User Management (FR-AUTH)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-AUTH-01 | User registration with email/password | High | 3 |
| FR-AUTH-02 | User login/logout with JWT tokens | High | 3 |
| FR-AUTH-03 | Password reset via email | Medium | 3 |
| FR-AUTH-04 | Optional Google OAuth sign-in | Low | 3 |
| FR-AUTH-05 | Secure session management with token refresh | High | 3 |
| FR-AUTH-06 | User profile management (currency, locale, month-start) | Medium | 3 |
| FR-AUTH-07 | User data export (GDPR compliance) | Low | 12 |
| FR-AUTH-08 | User account deletion workflow | Low | 12 |

### 2.2 Accounts & Payment Methods (FR-ACC)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-ACC-01 | Create/edit/archive financial accounts (cash, bank, wallet, card) | High | 4 |
| FR-ACC-02 | Archive accounts without losing historical transactions | High | 4 |
| FR-ACC-03 | Payment method labels for transactions | High | 4 |
| FR-ACC-04 | No storage of payment secrets, PINs, CVVs, full credentials | Critical | 4 |

### 2.3 Transactions (FR-TXN)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-TXN-01 | Create income transactions | High | 4 |
| FR-TXN-02 | Create expense transactions | High | 4 |
| FR-TXN-03 | Create transfer transactions (between accounts) | High | 4 |
| FR-TXN-04 | Create refund transactions | High | 4 |
| FR-TXN-05 | View transaction list with pagination | High | 4 |
| FR-TXN-06 | Search transactions by description/merchant | High | 4 |
| FR-TXN-07 | Filter transactions by date range, category, account, type, amount | High | 4 |
| FR-TXN-08 | Sort transactions by date, amount, category | Medium | 4 |
| FR-TXN-09 | Edit existing transactions | High | 4 |
| FR-TXN-10 | Delete transactions with confirmation | High | 4 |
| FR-TXN-11 | Transaction fields: amount, type, currency, date, description, category, account, payment method, notes, receipt | High | 4 |
| FR-TXN-12 | Decimal-safe money handling (no floating point errors) | Critical | 4 |
| FR-TXN-13 | Validation: required fields, positive amounts, valid dates, valid currencies | High | 4 |
| FR-TXN-14 | Transfers not counted as income/expense in summaries | Critical | 4 |
| FR-TXN-15 | Refunds correctly adjust category totals | High | 4 |

### 2.4 Categories (FR-CAT)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-CAT-01 | Default categories: Food, Transportation, Education, Shopping, Entertainment, Healthcare, Accommodation, Utilities, Travel, Others | High | 4 |
| FR-CAT-02 | Custom categories and subcategories | Medium | 4 |
| FR-CAT-03 | User override of ML category suggestions | High | 8 |
| FR-CAT-04 | Category CRUD operations | High | 4 |

### 2.5 Dashboard (FR-DASH)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-DASH-01 | Selected-period income, expense, net cash flow summaries | High | 5 |
| FR-DASH-02 | Budget position overview | High | 5 |
| FR-DASH-03 | Recent transactions list | High | 5 |
| FR-DASH-04 | Category distribution chart (expenses) | High | 5 |
| FR-DASH-05 | Income vs expense trend chart | High | 5 |
| FR-DASH-06 | Date range selector (day, week, month, quarter, year, custom) | High | 5 |
| FR-DASH-07 | Clear definitions and empty states | High | 5 |
| FR-DASH-08 | Responsive layout (desktop, tablet, mobile) | High | 5 |

### 2.6 Budget Management (FR-BUD)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-BUD-01 | Create overall budget for period (daily, weekly, monthly, custom) | High | 5 |
| FR-BUD-02 | Create category-specific budgets | High | 5 |
| FR-BUD-03 | Calculate spent, remaining, percentage used | High | 5 |
| FR-BUD-04 | Configurable budget warning thresholds (e.g., 50%, 75%, 90%) | Medium | 5 |
| FR-BUD-05 | Pace-of-spending warnings (projected vs budget) | Medium | 5 |
| FR-BUD-06 | Budget progress visualization | High | 5 |
| FR-BUD-07 | Budget vs actual comparison reports | Medium | 6 |

### 2.7 Savings Goals (FR-GOAL)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-GOAL-01 | Create savings goal with title, target amount, target date | High | 5 |
| FR-GOAL-02 | Track current amount toward goal | High | 5 |
| FR-GOAL-03 | Calculate required periodic contribution | High | 5 |
| FR-GOAL-04 | Show progress visualization | High | 5 |
| FR-GOAL-05 | What-if simulation for contribution changes | Medium | 12 |

### 2.8 Analytics & Reports (FR-RPT)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-RPT-01 | Period-over-period comparisons (MoM, YoY) | Medium | 6 |
| FR-RPT-02 | Category spending trends over time | Medium | 6 |
| FR-RPT-03 | Top merchants by spend | Medium | 6 |
| FR-RPT-04 | Monthly summary report | Medium | 6 |
| FR-RPT-05 | CSV export for transactions | Medium | 6 |
| FR-RPT-06 | CSV export for reports | Medium | 6 |
| FR-RPT-07 | PDF export for reports (later enhancement) | Low | 12 |
| FR-RPT-08 | Every chart total traceable to source transactions | High | 6 |

### 2.9 Recurring Payments (FR-REC)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-REC-01 | Detect recurring patterns from merchant/amount/date | Medium | 6 |
| FR-REC-02 | User confirms, edits, or dismisses suggestions | High | 6 |
| FR-REC-03 | Show expected date and estimated recurring cost | Medium | 6 |
| FR-REC-04 | Upcoming recurring payment notifications | Low | 12 |

### 2.10 Notifications (FR-NOTIF)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-NOTIF-01 | Budget alert notifications | Low | 12 |
| FR-NOTIF-02 | Upcoming recurring payment reminders | Low | 12 |
| FR-NOTIF-03 | Goal milestone notifications | Low | 12 |
| FR-NOTIF-04 | In-app notifications first, email/push later | Low | 12 |
| FR-NOTIF-05 | User-controlled frequency and privacy-conscious lock-screen text | Low | 12 |

### 2.11 Statement Import (FR-IMP)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-IMP-01 | Documented CSV import template | Medium | 6 |
| FR-IMP-02 | Preview parsed rows before import | High | 6 |
| FR-IMP-03 | Column mapping interface | Medium | 6 |
| FR-IMP-04 | Duplicate detection and review | High | 6 |
| FR-IMP-05 | User confirmation required before import | Critical | 6 |
| FR-IMP-06 | Specific PDF/bank format parsing (later) | Low | 12 |

### 2.12 Receipt Scanner / OCR (FR-OCR)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-OCR-01 | Receipt image upload/camera capture with validation | Medium | 11 |
| FR-OCR-02 | File type and size validation | High | 11 |
| FR-OCR-03 | Image preprocessing with OpenCV | Medium | 11 |
| FR-OCR-04 | OCR integration (EasyOCR/PaddleOCR/Tesseract evaluation) | Medium | 11 |
| FR-OCR-05 | Extract merchant, date, total, tax, items | Medium | 11 |
| FR-OCR-06 | ML categorization model suggests category | Medium | 11 |
| FR-OCR-07 | Show editable draft; require confirmation before saving | Critical | 11 |
| FR-OCR-08 | Store images privately with extraction confidence tracking | Medium | 11 |
| FR-OCR-09 | Measure and document field-level OCR accuracy | Medium | 11 |

### 2.13 ML: Transaction Categorization (FR-ML-CAT)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-ML-CAT-01 | Define categories and prepare labeled dataset | High | 8 |
| FR-ML-CAT-02 | Document dataset source and permissions | High | 8 |
| FR-ML-CAT-03 | Clean descriptions, preprocess text | High | 8 |
| FR-ML-CAT-04 | Train/validation/test split | High | 8 |
| FR-ML-CAT-05 | TF-IDF + Logistic Regression baseline | High | 8 |
| FR-ML-CAT-06 | Compare at least one alternative classifier | Medium | 8 |
| FR-ML-CAT-07 | Evaluate macro-F1, precision/recall, confusion matrix | High | 8 |
| FR-ML-CAT-08 | Save preprocessing pipeline + model + metadata together | High | 8 |
| FR-ML-CAT-09 | FastAPI prediction endpoint with confidence threshold | High | 8 |
| FR-ML-CAT-10 | User corrections collected with consent | Medium | 8 |
| FR-ML-CAT-11 | Low confidence asks for user confirmation | High | 8 |
| FR-ML-CAT-12 | Production model not silently retrained from user edits | Critical | 8 |

### 2.14 ML: Forecasting (FR-ML-FCST)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-ML-FCST-01 | Daily/weekly/monthly spending features | High | 9 |
| FR-ML-FCST-02 | Simple forecast baseline (moving average, etc.) | High | 9 |
| FR-ML-FCST-03 | Compare regression/time-series approaches | Medium | 9 |
| FR-ML-FCST-04 | Chronological/time-based validation (no time leakage) | Critical | 9 |
| FR-ML-FCST-05 | Report MAE/RMSE and minimum-history requirements | High | 9 |
| FR-ML-FCST-06 | Display forecasts as estimates with confidence intervals | High | 9 |
| FR-ML-FCST-07 | Insufficient history produces clear unavailable state | High | 9 |

### 2.15 ML: Anomaly Detection (FR-ML-ANOM)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-ML-ANOM-01 | Rule-based anomaly flags (amount, frequency, merchant) | High | 9 |
| FR-ML-ANOM-02 | Compare Isolation Forest or LOF | Medium | 9 |
| FR-ML-ANOM-03 | Review false positives and tune thresholds | High | 9 |
| FR-ML-ANOM-04 | Explain alerts using user's history comparisons | High | 9 |
| FR-ML-ANOM-05 | Display anomaly flags as review prompts, not fraud claims | Critical | 9 |

### 2.16 AI Assistant (FR-AI)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-AI-01 | Define supported question types and data permissions | High | 10 |
| FR-AI-02 | Backend functions: totals, comparisons, top categories, trends | High | 10 |
| FR-AI-03 | LLM integration through backend (no API keys in client) | Critical | 10 |
| FR-AI-04 | Pass verified calculated results to LLM for explanation | Critical | 10 |
| FR-AI-05 | State date range and evidence in responses | High | 10 |
| FR-AI-06 | Label estimates and unsupported advice clearly | Critical | 10 |
| FR-AI-07 | Test prompt injection and cross-user data boundaries | Critical | 10 |
| FR-AI-08 | Chat UI and insight cards | High | 10 |
| FR-AI-09 | Deterministic savings/budget recommendation rules | Medium | 10 |
| FR-AI-10 | Core app works when LLM service is down | Critical | 10 |

### 2.17 Mobile-Specific Features (FR-MOB)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-MOB-01 | React Native + Expo + TypeScript app | High | 7 |
| FR-MOB-02 | Sign-in and secure session handling | High | 7 |
| FR-MOB-03 | Connect to existing FastAPI endpoints | High | 7 |
| FR-MOB-04 | Mobile home summary and quick-add expense | High | 7 |
| FR-MOB-05 | Recent categories, date/amount input, validation | High | 7 |
| FR-MOB-06 | Transaction history and budget progress | High | 7 |
| FR-MOB-07 | Camera/receipt upload entry point | Medium | 7 |
| FR-MOB-08 | Android permissions, network failure, small screens testing | High | 7 |
| FR-MOB-09 | Shared web/mobile data (same backend) | Critical | 7 |
| FR-MOB-10 | Push notifications (removed by product decision 2027-01-02) | Low | Removed from current scope |
| FR-MOB-11 | Optional speech-to-text expense draft | Low | 11 |
| FR-MOB-12 | Offline drafts (later enhancement) | Low | 12 |

### 2.18 Advanced Features (FR-ADV)
| ID | Requirement | Priority | Phase |
|----|-------------|----------|-------|
| FR-ADV-01 | Financial health indicator with documented formula | Low | 12 |
| FR-ADV-02 | Scenario simulator for hypothetical changes | Low | 12 |
| FR-ADV-03 | Spending clustering (when sufficient data) | Low | 12 |
| FR-ADV-04 | Shared expenses (groups, split costs, permissions) | Low | 12 |
| FR-ADV-05 | Multi-currency support with explicit conversion | Low | 12 |
| FR-ADV-06 | Push/email notifications with user controls | Low | 12 |
| FR-ADV-07 | Explainability details for ML outputs (SHAP) | Low | 12 |

---

## 3. Non-Functional Requirements

### 3.1 Security (NFR-SEC)
| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-SEC-01 | HTTPS enforced for all communications | Critical |
| NFR-SEC-02 | Environment variables for all secrets; never commit secrets | Critical |
| NFR-SEC-03 | Backend token verification; never trust client-supplied user_id | Critical |
| NFR-SEC-04 | PostgreSQL Row Level Security (RLS) on all user-owned tables | Critical |
| NFR-SEC-05 | RLS tested with multiple users proving data isolation | Critical |
| NFR-SEC-06 | File upload validation (type, size, private storage) | High |
| NFR-SEC-07 | No storage of UPI PINs, bank passwords, CVVs, full payment credentials | Critical |
| NFR-SEC-08 | Rate limiting on sensitive endpoints | High |
| NFR-SEC-09 | AI protected from prompt injection and data leakage | Critical |
| NFR-SEC-10 | Sensitive transaction descriptions kept out of ordinary logs | High |
| NFR-SEC-11 | User data export and deletion workflows (GDPR) | Medium |

### 3.2 Performance (NFR-PERF)
| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-PERF-01 | API response time < 200ms for simple queries | High |
| NFR-PERF-02 | API response time < 500ms for complex queries | Medium |
| NFR-PERF-03 | Dashboard loads in < 2 seconds | High |
| NFR-PERF-04 | Mobile app transaction entry < 1 second | High |
| NFR-PERF-05 | Database queries optimized with proper indexes | High |
| NFR-PERF-06 | Pagination for all list endpoints | High |

### 3.3 Reliability (NFR-REL)
| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-REL-01 | 99.9% uptime for production services | High |
| NFR-REL-02 | Automated backups for database | High |
| NFR-REL-03 | Health check endpoints for all services | High |
| NFR-REL-04 | Error monitoring and alerting | High |
| NFR-REL-05 | Core financial operations work when AI/ML services unavailable | Critical |
| NFR-REL-06 | Graceful degradation for ML features | High |

### 3.4 Usability (NFR-USE)
| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-USE-01 | Responsive design: desktop, tablet, mobile web | High |
| NFR-USE-02 | Accessible color contrast (WCAG AA) | High |
| NFR-USE-03 | Clear loading, empty, success, error states | High |
| NFR-USE-04 | Helpful error messages (not technical jargon) | High |
| NFR-USE-05 | Smooth interactions and subtle animations | Medium |
| NFR-USE-06 | Professional fintech appearance (Linear, Stripe, Ramp quality) | High |

### 3.5 Maintainability (NFR-MAINT)
| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-MAINT-01 | Clean, modular architecture with separation of concerns | High |
| NFR-MAINT-02 | TypeScript strict mode throughout | High |
| NFR-MAINT-03 | Comprehensive API documentation (OpenAPI) | Medium |
| NFR-MAINT-04 | Database migrations for all schema changes | High |
| NFR-MAINT-05 | Centralized error handling | High |
| NFR-MAINT-06 | Consistent naming conventions | High |
| NFR-MAINT-07 | Input validation at API boundaries | High |

### 3.6 Scalability (NFR-SCALE)
| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-SCALE-01 | Horizontal scaling for backend services | Medium |
| NFR-SCALE-02 | Database connection pooling | High |
| NFR-SCALE-03 | Caching strategy for frequent queries | Medium |

### 3.7 Testing (NFR-TEST)
| ID | Requirement | Priority |
|----|-------------|----------|
| NFR-TEST-01 | Unit tests for financial calculations (totals, budgets, refunds, transfers, date boundaries, currency) | High |
| NFR-TEST-02 | API tests for auth, validation, pagination, CRUD, permissions | High |
| NFR-TEST-03 | RLS tests proving cross-user data isolation | Critical |
| NFR-TEST-04 | Frontend tests for forms, filters, charts, states | High |
| NFR-TEST-05 | Mobile tests for quick entry, camera, network loss, notifications | High |
| NFR-TEST-06 | Import tests for valid, invalid, duplicate, malformed files | High |
| NFR-TEST-07 | ML metrics: macro-F1 for categorization, MAE/RMSE for forecasting, anomaly precision/false-positive review, OCR field accuracy | High |
| NFR-TEST-08 | Regression testing after each phase | High |

---

## 4. Data Requirements

### 4.1 Data Entities
- **User/Profile**: Authentication, preferences, settings
- **Account**: Financial accounts (cash, bank, wallet, card)
- **Category**: Transaction categories (default + custom, hierarchical)
- **Transaction**: Income, expense, transfer, refund with full metadata
- **Budget**: Overall and category-specific budgets with periods
- **Goal**: Savings goals with targets and progress
- **RecurringPayment**: Detected/confirmed recurring transactions
- **Receipt**: OCR-processed receipt images with extraction data
- **Notification**: In-app notifications for alerts and reminders

### 4.2 Data Integrity Rules
- All user-owned data protected by RLS
- UUID primary keys for all tables
- Foreign key constraints for relationships
- CHECK constraints for data validity (positive amounts, valid types)
- Timestamps (created_at, updated_at) on all tables
- Soft deletes for transactions (archive, not delete)

### 4.3 Currency Handling
- Store amounts as integer minor units (cents) or DECIMAL(19,4)
- ISO 4217 currency codes
- User preferred currency in profile
- Exchange rates for multi-currency (Phase 12)

---

## 5. Interface Requirements

### 5.1 User Interfaces
- Web: React + Tailwind CSS, responsive breakpoints
- Mobile: React Native + Expo, iOS/Android
- Design system: consistent colors, typography, spacing, components

### 5.2 API Interfaces
- RESTful JSON API
- OpenAPI 3.0 specification
- Standardized error responses
- Pagination (cursor or offset-based)
- Versioning strategy

### 5.3 External Interfaces
- Supabase Auth (OAuth providers)
- OCR service (local or cloud)
- LLM API (OpenAI/Anthropic/self-hosted)
- Email service (notifications)

---

## 6. Constraints

### 6.1 Technical Constraints
- Must use specified technology stack
- Waterfall development methodology
- No direct bank integrations without compliance
- No storage of sensitive payment credentials

### 6.2 Regulatory Constraints
- GDPR compliance for EU users (data export/deletion)
- Financial data privacy regulations
- No financial advice licensing

### 6.3 Environmental Constraints
- Development: local + Supabase dev project
- Staging: separate Supabase project
- Production: separate Supabase project
- CI/CD pipeline required

---

## 7. Assumptions and Dependencies

### 7.1 Assumptions
- Users have internet connectivity for core features
- Modern browsers for web app
- iOS 15+ / Android 10+ for mobile app
- Supabase provides managed PostgreSQL and Auth

### 7.2 Dependencies
- Supabase account and projects
- LLM API access (for AI assistant)
- OCR library selection and licensing
- Deployment platform accounts (Vercel, Render)

---

## 8. Requirement Traceability
See REQUIREMENT_TRACEABILITY_MATRIX.md for complete mapping of requirements to phases, implementation locations, test cases, and status.