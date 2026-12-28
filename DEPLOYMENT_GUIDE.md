# SmartSpend AI - Deployment Guide

## 1. Overview

This guide covers deployment for all environments: Development, Staging, and Production.

### Architecture
```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│    Vercel       │     │     Render      │     │    Supabase     │
│  (Web Frontend) │◄───►│  (FastAPI Back) │◄───►│  (PostgreSQL +  │
│                 │     │  Dockerized     │     │   Auth + Storage)│
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

---

## 2. Prerequisites

### Accounts Needed
- [ ] GitHub (repository host)
- [ ] Vercel (frontend hosting)
- [ ] Render (backend hosting)
- [ ] Supabase (database + auth + storage)
- [ ] OpenAI API (or alternative LLM provider)
- [ ] Sentry (error monitoring)
- [ ] Optional: Cloud OCR API (if not self-hosted)

### Local Tools
- Node.js 20+
- Python 3.11+
- Docker
- Git
- Vercel CLI (`npm i -g vercel`)
- Render CLI (optional)
- Supabase CLI (`npm i -g supabase`)

---

## 3. Environment Configuration

### 3.1 Environment Variables

#### Frontend (Vercel)
```bash
# .env.production (Vercel dashboard)
VITE_API_URL=https://api.smartspend.ai
VITE_SUPABASE_URL=https://xxx.supabase.co
VITE_SUPABASE_ANON_KEY=xxx
VITE_APP_NAME=SmartSpend AI
```

#### Backend (Render)
```bash
# Render dashboard - Environment Variables
# Core
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=info

# Supabase
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_ANON_KEY=xxx
SUPABASE_SERVICE_ROLE_KEY=xxx  # Secret!
SUPABASE_JWKS_URL=https://xxx.supabase.co/auth/v1/.well-known/jwks.json
SUPABASE_ISSUER=https://xxx.supabase.co/auth/v1
SUPABASE_AUDIENCE=authenticated

# Database (Supabase connection pooler)
DATABASE_URL=postgresql://user:pass@xxx.supabase.co:5432/postgres?pgbouncer=true

# Security
SECRET_KEY=xxx  # For internal JWT signing if needed
CORS_ORIGINS=https://smartspend.ai,https://www.smartspend.ai,https://app.smartspend.ai

# AI/LLM
OPENAI_API_KEY=xxx  # Secret!
LLM_MODEL=gpt-4o-mini
LLM_MAX_TOKENS=2000
LLM_TEMPERATURE=0.3

# OCR (if cloud)
OCR_ENGINE=easyocr  # or paddleocr, tesseract
OCR_API_KEY=xxx  # If using cloud OCR

# Monitoring
SENTRY_DSN=xxx
SENTRY_ENVIRONMENT=production

# File Storage
SUPABASE_STORAGE_BUCKET=receipts
MAX_UPLOAD_SIZE=10485760  # 10MB
```

#### Supabase (Dashboard)
- Project created
- Auth providers enabled (Email, Google OAuth)
- Storage bucket `receipts` created (private)
- RLS policies applied via migrations
- Database extensions: `uuid-ossp`, `pg_trgm` (for search)

---

## 4. Local Development Setup

### 4.1 Clone & Install
```bash
git clone https://github.com/yourusername/SmartSpend-AI.git
cd SmartSpend-AI

# Backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env.local
# Edit .env.local with local Supabase dev project credentials

# Frontend
cd ../apps/web
npm ci
cp .env.example .env.local
# Edit .env.local with local backend URL

# Mobile (Phase 7+)
cd ../mobile
npm ci
cp .env.example .env.local
```

### 4.2 Supabase Local Development
```bash
# Install Supabase CLI
npm install -g supabase

# Start local Supabase
supabase start

# Apply migrations
supabase db reset

# Or link to remote dev project
supabase link --project-ref <project-ref>
supabase db push
```

### 4.3 Run Locally
```bash
# Terminal 1: Backend
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend
cd apps/web
npm run dev

# Terminal 3: Mobile (Phase 7+)
cd mobile
npx expo start
```

### 4.4 Verify Health
```bash
# Backend health
curl http://localhost:8000/health

# Frontend
open http://localhost:5173
```

---

## 5. Database Migrations

### 5.1 Creating Migrations
```bash
cd backend

# Auto-generate from model changes (alembic)
alembic revision --autogenerate -m "description"

# Or manual SQL migration for Supabase
# Create file: supabase/migrations/YYYYMMDDHHMMSS_description.sql
```

### 5.2 Applying Migrations
```bash
# Local
supabase db reset  # Resets and applies all

# Staging/Production (via Supabase Dashboard or CLI)
supabase db push  # Pushes local migrations to remote
```

### 5.3 Migration Best Practices
- Always test on staging first
- Include rollback plan in migration file comments
- Never modify applied migrations - create new ones
- Use `IF NOT EXISTS` for idempotency
- Backup before major migrations

---

## 6. CI/CD Pipeline

### 6.1 GitHub Actions Workflow
```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      # Backend
      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install backend deps
        run: |
          cd backend
          pip install -r requirements-dev.txt
      
      - name: Run backend tests
        run: |
          cd backend
          pytest tests/ -v --cov=app --cov-report=xml
      
      # Frontend
      - name: Setup Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
          cache-dependency-path: apps/web/package-lock.json
      
      - name: Install frontend deps
        run: |
          cd apps/web
          npm ci
      
      - name: Run frontend tests
        run: |
          cd apps/web
          npm run test -- --coverage
      
      - name: Type check
        run: |
          cd apps/web
          npm run type-check
      
      - name: Lint
        run: |
          cd apps/web
          npm run lint
      
      # Mobile (when added)
      # - name: Mobile tests
      
      # Upload coverage
      - uses: codecov/codecov-action@v3

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run security tests
        run: |
          cd backend
          pip install -r requirements-dev.txt
          pytest tests/security/ -v
      
      - name: Dependency scan
        uses: github/super-linter@v4
```

### 6.2 Deploy Workflow
```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  deploy-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Deploy to Vercel
        uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
          vercel-args: '--prod'
  
  deploy-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Deploy to Render
        # Render auto-deploys on push to main
        # Or use Render API
        run: |
          curl -X POST "https://api.render.com/v1/services/${{ secrets.RENDER_SERVICE_ID }}/deploys" \
            -H "Authorization: Bearer ${{ secrets.RENDER_API_KEY }}"
  
  deploy-db:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Push migrations to Supabase
        run: |
          npx supabase link --project-ref ${{ secrets.SUPABASE_PROJECT_REF }}
          npx supabase db push
        env:
          SUPABASE_ACCESS_TOKEN: ${{ secrets.SUPABASE_ACCESS_TOKEN }}
```

---

## 7. Staging Deployment

### 7.1 Staging Environment
- Separate Supabase project: `smartspend-staging`
- Vercel preview deployments (auto on PR)
- Render staging service
- Environment variables prefixed with `STAGING_`

### 7.2 Staging Verification Checklist
- [ ] Health endpoint returns healthy
- [ ] Auth flow works (signup, login, refresh)
- [ ] RLS isolation verified with test users
- [ ] All API endpoints respond correctly
- [ ] Frontend loads and connects to backend
- [ ] ML endpoints return predictions
- [ ] OCR upload works
- [ ] AI assistant responds
- [ ] Mobile app connects (Phase 7+)

---

## 8. Production Deployment

### 8.1 Pre-Deployment Checklist
- [ ] All CI checks passing
- [ ] Security tests passing
- [ ] Performance benchmarks met
- [ ] Database migrations tested on staging
- [ ] Rollback plan documented
- [ ] Team notified of deployment window
- [ ] Monitoring alerts configured

### 8.2 Deployment Steps
```bash
# 1. Tag release
git tag -a v1.0.0 -m "Release v1.0.0 - Production MVP"
git push origin v1.0.0

# 2. GitHub Actions triggers deploy
# Monitor: https://github.com/yourusername/SmartSpend-AI/actions

# 3. Verify production
curl https://api.smartspend.ai/health
open https://smartspend.ai

# 4. Smoke tests
# - Sign up new user
# - Create transaction
# - View dashboard
# - Check budgets/goals
```

### 8.3 Rollback Procedure
```bash
# Frontend (Vercel)
# Dashboard → Deployments → Previous → Promote to Production

# Backend (Render)
# Dashboard → Deploys → Previous → Manual Deploy

# Database (Supabase)
# If migration caused issue:
# 1. Revert migration in code
# 2. Create new migration with rollback SQL
# 3. Deploy backend with rollback migration
# 4. Or: Supabase Point-in-Time Recovery (PITR)
```

---

## 9. Monitoring & Observability

### 9.1 Health Checks
```python
# backend/app/api/v1/health.py
@router.get("/health")
async def health_check():
    checks = {
        "database": await check_database(),
        "supabase_auth": await check_supabase_auth(),
        "redis": await check_redis(),  # if used
    }
    healthy = all(checks.values())
    return {
        "status": "healthy" if healthy else "degraded",
        "checks": checks,
        "version": settings.VERSION,
    }
```

### 9.2 Key Metrics to Monitor
| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| API P95 Latency | < 200ms | > 500ms |
| Error Rate | < 0.1% | > 1% |
| DB Connection Pool | < 80% | > 90% |
| Auth Success Rate | > 99% | < 95% |
| ML Inference Time | < 50ms | > 200ms |
| OCR Processing | < 5s | > 15s |

### 9.3 Alerting (Sentry + Render/Vercel)
- Error spikes → PagerDuty/Slack
- Performance degradation → Slack
- Deployment failures → Slack
- Database issues → PagerDuty

---

## 10. Backup & Disaster Recovery

### 10.1 Supabase Backups
- Automatic daily backups (7-day retention)
- Point-in-time recovery (PITR) enabled
- Manual backup before major migrations

### 10.2 Recovery Time Objectives
| Scenario | RTO | RPO |
|----------|-----|-----|
| Single service down | 5 min | 0 |
| Database corruption | 30 min | 5 min |
| Region outage | 2 hours | 1 hour |
| Complete loss | 4 hours | 24 hours |

### 10.3 DR Test Schedule
- Quarterly: Restore staging from production backup
- Annual: Full failover test

---

## 11. Security Hardening (Production)

### 11.1 Checklist
- [ ] All secrets in platform secret managers (not env vars in code)
- [ ] HTTPS enforced (HSTS headers)
- [ ] Security headers configured
- [ ] CORS restricted to production domains only
- [ ] Rate limiting active on all endpoints
- [ ] WAF rules configured (if available)
- [ ] Dependency scanning in CI
- [ ] Container runs as non-root
- [ ] Read-only filesystem for containers
- [ ] Audit logs enabled

### 11.2 Penetration Testing
- Annual third-party pen test
- Bug bounty program (optional)
- Regular dependency updates

---

## 12. Scaling Considerations

### 12.1 Horizontal Scaling
- **Frontend**: Vercel Edge Network (automatic)
- **Backend**: Render auto-scaling (configure min/max instances)
- **Database**: Supabase read replicas (if needed)
- **Cache**: Redis for session/cache (Phase 13+)

### 12.2 Database Optimization
- Connection pooling (PgBouncer via Supabase)
- Indexes on all query patterns
- Partition `transactions` by month (if > 10M rows)
- Materialized views for complex reports

---

## 13. Domain & SSL

### 13.1 Custom Domain Setup
```bash
# Vercel: Add domain in dashboard
# DNS: CNAME www → cname.vercel-dns.com
# DNS: A @ → 76.76.21.21 (Vercel Anycast)

# Render: Add custom domain
# DNS: CNAME api → your-service.onrender.com
```

### 13.2 SSL
- Automatic via Vercel/Render (Let's Encrypt)
- HSTS enabled
- Certificate transparency monitoring

---

## 14. Cost Optimization

### 14.1 Estimated Monthly Costs (Production)
| Service | Tier | Est. Cost |
|---------|------|-----------|
| Vercel | Pro | $20 |
| Render | Starter + scaling | $50-200 |
| Supabase | Pro | $25 |
| OpenAI API | Usage-based | $10-100 |
| Sentry | Team | $26 |
| **Total** | | **~$130-400/month** |

### 14.2 Optimization Tips
- Cache frequent queries (Redis)
- Optimize ML model inference (batch, quantize)
- Use Vercel ISR for static pages
- Monitor and alert on cost anomalies

---

## 15. Runbook: Common Operations

### 15.1 Add New Developer
1. Add to GitHub repo with write access
2. Add to Vercel/Render/Supabase teams
3. Share `.env.example` files
4. Run local setup guide

### 15.2 Rotate Secrets
```bash
# Supabase: Dashboard → Settings → API → Regenerate keys
# Update in Vercel/Render environment variables
# Redeploy services
```

### 15.3 Database Maintenance
```sql
-- Analyze table statistics
ANALYZE transactions;

-- Reindex (if needed)
REINDEX TABLE transactions;

-- Vacuum (auto in Supabase, but can trigger)
VACUUM ANALYZE transactions;
```

### 15.4 Scale Backend
```bash
# Render Dashboard → Service → Scaling
# Adjust: Min instances, Max instances, CPU/Memory
```

---

## 16. Support Contacts

| Service | Support |
|---------|---------|
| Vercel | https://vercel.com/support |
| Render | https://render.com/docs/support |
| Supabase | https://supabase.com/support |
| Sentry | https://sentry.io/support |

---

*Keep this guide updated as infrastructure evolves.*
---

## Remediation-build deployment warning

The local SQLite backend is for development and verification only. Before production deployment, align the SQLAlchemy ORM schema with the actual Supabase PostgreSQL schema, implement and verify request-scoped RLS enforcement, apply migrations to a separate test project, configure a strong `SECRET_KEY`, configure SMTP or Supabase password recovery, configure Google OAuth in Supabase, and run the full CI and browser test suite. See `PHASE_0-4_EXTERNAL_CONFIGURATION_REQUIRED.md` and `PHASE_0-4_REMEDIATION_STATUS.md`.
