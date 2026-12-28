# SmartSpend AI - Testing Documentation

## 1. Testing Strategy Overview

Testing happens **throughout development**, not only at the end. Every phase has its own testing strategy and must pass before phase completion.

### Testing Pyramid
```
        E2E Tests (Few)
       /                \
   Integration Tests (Many)
  /                        \
Unit Tests (Many)        Contract Tests
```

### Test Categories by Phase

| Phase | Unit | Integration | API | Frontend | Mobile | Security | ML | Performance |
|-------|------|-------------|-----|----------|--------|----------|-----|-------------|
| 2 | ✓ | | | ✓ | | | | |
| 3 | ✓ | ✓ | ✓ | ✓ | | ✓ | | |
| 4 | ✓ | ✓ | ✓ | ✓ | | ✓ | | |
| 5 | ✓ | ✓ | ✓ | ✓ | | ✓ | | |
| 6 | ✓ | ✓ | ✓ | ✓ | | ✓ | | |
| 7 | ✓ | ✓ | ✓ | | ✓ | ✓ | | |
| 8 | ✓ | ✓ | ✓ | ✓ | | | ✓ | |
| 9 | ✓ | ✓ | ✓ | ✓ | | | ✓ | |
| 10 | ✓ | ✓ | ✓ | ✓ | | ✓ | | |
| 11 | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ | |
| 12 | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ | |
| 13 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

---

## 2. Unit Testing

### 2.1 Backend (Python + Pytest)

#### Structure
```
backend/tests/unit/
├── test_money.py              # Decimal-safe money handling
├── test_transaction_rules.py  # Transfer, refund logic
├── test_budget_calculations.py
├── test_goal_calculations.py
├── test_category_logic.py
├── test_date_utils.py
├── test_validation.py
└── conftest.py                # Fixtures
```

#### Key Test Cases

**Money Handling (NFR-TEST-01)**
```python
# test_money.py
def test_amount_storage_minor_units():
    # 10.50 USD → 1050 minor units
    assert to_minor(Decimal("10.50")) == 1050
    assert from_minor(1050) == Decimal("10.50")

def test_precision_no_float_errors():
    # 0.1 + 0.2 = 0.3 exactly
    assert from_minor(to_minor(Decimal("0.1")) + to_minor(Decimal("0.2"))) == Decimal("0.3")

def test_currency_conversion_rounding():
    # Half-even rounding for financial accuracy
```

**Transaction Rules**
```python
# test_transaction_rules.py
def test_transfer_creates_two_transactions():
    # Creates outgoing + incoming, linked by transfer_pair_id
    # Neither counted as income/expense

def test_refund_links_to_original():
    # Creates refund transaction
    # Links via refund_original_id
    # Subtracts from original category total

def test_transfer_not_in_summaries():
    # Net cash flow = income - expense only
    # Transfers excluded
```

**Budget Calculations**
```python
# test_budget_calculations.py
def test_budget_spent_calculation():
    # Sum of expense transactions in period/category
    # Excludes transfers, refunds

def test_budget_percentage():
    # spent / budget * 100
    # Handles zero budget

def test_budget_pace_projection():
    # Daily average * days remaining
```

### 2.2 Frontend (TypeScript + Vitest + React Testing Library)

#### Structure
```
apps/web/src/
├── components/ui/__tests__/
├── hooks/__tests__/
├── utils/__tests__/
└── services/__tests__/
```

#### Key Test Cases
```typescript
// test_money.ts
test('formatMoney displays correctly', () => {
  expect(formatMoney(1050)).toBe('$10.50');
  expect(formatMoney(-1050)).toBe('-$10.50');
  expect(formatMoney(0)).toBe('$0.00');
});

// test_validation.ts
test('validateTransaction rejects negative amount', () => {
  const result = validateTransaction({ amount: -10, ...valid });
  expect(result.errors.amount).toBe('Amount must be positive');
});

// test_DateRangePicker.tsx
test('date range updates URL params', () => {
  render(<DateRangePicker />);
  fireEvent.click(screen.getByText('Last Month'));
  expect(mockRouter.push).toHaveBeenCalledWith('?period=last_month');
});
```

### 2.3 Mobile (TypeScript + Jest + React Native Testing Library)

#### Structure
```
mobile/src/
├── components/__tests__/
├── hooks/__tests__/
├── utils/__tests__/
└── screens/__tests__/
```

---

## 3. Integration Testing

### 3.1 Backend API Integration
```
backend/tests/integration/
├── test_auth_flow.py
├── test_transactions_crud.py
├── test_budgets_crud.py
├── test_goals_crud.py
├── test_reports.py
├── test_imports.py
├── test_recurring.py
├── test_ocr.py
└── conftest.py
```

#### Test Patterns
```python
# test_transactions_crud.py
async def test_create_expense_transaction(client, auth_headers, test_account, test_category):
    response = await client.post(
        "/api/v1/transactions",
        json={
            "account_id": str(test_account.id),
            "category_id": str(test_category.id),
            "amount_minor": 2500,
            "currency": "USD",
            "type": "expense",
            "date": "2024-01-15",
            "description": "Coffee",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["amount_minor"] == 2500
    assert data["type"] == "expense"

async def test_user_cannot_access_other_user_transaction(client, auth_headers_user1, auth_headers_user2, test_transaction):
    # User 2 tries to GET user 1's transaction
    response = await client.get(f"/api/v1/transactions/{test_transaction.id}", headers=auth_headers_user2)
    assert response.status_code == 404  # Not found (RLS)

async def test_transfer_creates_pair(client, auth_headers, test_account1, test_account2):
    response = await client.post(
        "/api/v1/transactions/transfer",
        json={
            "from_account_id": str(test_account1.id),
            "to_account_id": str(test_account2.id),
            "amount_minor": 10000,
            "date": "2024-01-15",
            "description": "Transfer to savings",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    # Verify two transactions created with transfer_pair_id linking
```

### 3.2 Database Integration
```python
# test_rls_integration.py
async def test_rls_isolation_all_tables(db_session, user1, user2):
    tables = ['accounts', 'categories', 'transactions', 'budgets', 'goals', 'recurring_payments', 'receipts', 'notifications']
    
    for table in tables:
        # User 1 inserts
        await db_session.execute(f"INSERT INTO {table} (user_id, ...) VALUES ('{user1.id}', ...)")
        
        # User 2 queries - should see 0 rows
        result = await db_session.execute(f"SELECT * FROM {table}", 
            execution_options={"rls_user": user2.id})
        assert len(result.fetchall()) == 0
```

---

## 4. API Testing

### 4.1 Contract Testing (OpenAPI)
- Validate all endpoints match OpenAPI spec
- Request/response schema validation
- Automated via CI on PR

### 4.2 Endpoint Test Coverage

| Endpoint Category | Tests |
|-------------------|-------|
| Auth | Register, login, refresh, logout, reset, me |
| Users | GET/PATCH/DELETE /users/me |
| Accounts | CRUD, archive, reorder |
| Categories | CRUD, system + custom |
| Transactions | CRUD, list/filter/sort/paginate, transfer, refund |
| Budgets | CRUD, progress calculation |
| Goals | CRUD, progress, contribution calc |
| Reports | Summary, category, trend, monthly, export |
| Recurring | CRUD, confirm/dismiss, detection |
| Imports | Preview, confirm, template |
| OCR | Upload, process, status |
| ML Categorize | Predict, feedback |
| ML Forecast | Get forecast |
| ML Anomaly | Get anomalies |
| AI Assistant | Chat |

### 4.3 API Test Example
```python
# test_api_validation.py
async def test_transaction_validation_errors(client, auth_headers):
    # Missing required fields
    response = await client.post("/api/v1/transactions", json={}, headers=auth_headers)
    assert response.status_code == 422
    errors = response.json()["error"]["details"]
    assert any(e["field"] == "amount_minor" for e in errors)
    assert any(e["field"] == "type" for e in errors)
    assert any(e["field"] == "date" for e in errors)

async def test_pagination(client, auth_headers, many_transactions):
    # First page
    response = await client.get("/api/v1/transactions?limit=10", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 10
    assert "next_cursor" in data
    
    # Second page
    response = await client.get(f"/api/v1/transactions?limit=10&cursor={data['next_cursor']}", headers=auth_headers)
    assert len(response.json()["items"]) == 10
```

---

## 5. Frontend Testing

### 5.1 Component Testing
```typescript
// TransactionForm.test.tsx
test('form submits valid transaction', async () => {
  render(<TransactionForm onSubmit={mockSubmit} />);
  
  fireEvent.change(screen.getByLabelText('Amount'), { target: { value: '25.50' } });
  fireEvent.change(screen.getByLabelText('Date'), { target: { value: '2024-01-15' } });
  fireEvent.click(screen.getByRole('combobox', { name: /category/i }));
  fireEvent.click(screen.getByText('Food & Dining'));
  fireEvent.click(screen.getByRole('button', { name: /save/i }));
  
  await waitFor(() => expect(mockSubmit).toHaveBeenCalledWith(
    expect.objectContaining({ amount_minor: 2550 })
  ));
});

test('shows error for invalid amount', async () => {
  render(<TransactionForm onSubmit={mockSubmit} />);
  fireEvent.change(screen.getByLabelText('Amount'), { target: { value: '-10' } });
  fireEvent.click(screen.getByRole('button', { name: /save/i }));
  
  expect(screen.getByText('Amount must be positive')).toBeInTheDocument();
});
```

### 5.2 Hook Testing
```typescript
// useTransactions.test.ts
test('fetchTransactions loads and caches data', async () => {
  const { result } = renderHook(() => useTransactions());
  
  await waitFor(() => expect(result.current.isLoading).toBe(false));
  expect(result.current.data).toHaveLength(5);
  
  // Second call uses cache
  const { result: result2 } = renderHook(() => useTransactions());
  expect(result2.current.data).toHaveLength(5); // Immediate from cache
});
```

### 5.3 Visual Regression (Storybook + Chromatic)
- Every UI component in Storybook
- Visual snapshots on PR
- Catch unintended visual changes

---

## 6. Mobile Testing

### 6.1 Unit/Component (Jest)
```typescript
// QuickAddScreen.test.tsx
test('quick add saves expense in under 10 seconds', async () => {
  const start = Date.now();
  render(<QuickAddScreen />);
  
  fireEvent.press(screen.getByText('Expense'));
  fireEvent.changeText(screen.getByPlaceholderText('Amount'), '15.00');
  fireEvent.press(screen.getByText('Food & Dining'));
  fireEvent.press(screen.getByText('Cash'));
  fireEvent.press(screen.getByText('Save'));
  
  await waitFor(() => expect(mockApi.createTransaction).toHaveBeenCalled());
  const duration = Date.now() - start;
  expect(duration).toBeLessThan(10000); // 10 seconds
});
```

### 6.2 E2E (Detox)
```javascript
// e2e/quickAdd.test.js
describe('Quick Add Flow', () => {
  beforeAll(async () => {
    await device.launchApp({ newInstance: true, delete: true });
    await login('test@example.com', 'password');
  });

  it('should add expense from home screen', async () => {
    await element(by.id('fab-quick-add')).tap();
    await element(by.id('type-expense')).tap();
    await element(by.id('amount-input')).typeText('25.00');
    await element(by.id('category-food')).tap();
    await element(by.id('account-cash')).tap();
    await element(by.id('save-button')).tap();
    
    await expect(element(by.text('Expense saved'))).toBeVisible();
    
    // Verify on web
    await verifyOnWeb('test@example.com', 'Expense: $25.00 Food & Dining');
  });
});
```

### 6.3 Device Testing Matrix
| Device | OS | Test Type |
|--------|-----|-----------|
| iPhone 15 | iOS 17 | Detox + Manual |
| iPhone SE | iOS 17 | Manual (small screen) |
| Pixel 8 | Android 14 | Detox + Manual |
| Galaxy S23 | Android 14 | Manual |
| Tablet (iPad) | iOS 17 | Manual (landscape) |

---

## 7. Security Testing

### 7.1 RLS Testing (Critical - NFR-TEST-03)
```python
# tests/security/test_rls.py
import pytest

class TestRowLevelSecurity:
    """Verify users cannot access other users' data"""
    
    @pytest.fixture
    def user1_token(self): ...
    @pytest.fixture
    def user2_token(self): ...
    
    def test_transactions_isolation(self, client, user1_token, user2_token, user1_transaction):
        # User 1 creates transaction
        # User 2 tries to read
        response = client.get(f"/api/v1/transactions/{user1_transaction.id}", 
                             headers={"Authorization": f"Bearer {user2_token}"})
        assert response.status_code == 404  # RLS hides it
        
        # User 2 tries to update
        response = client.patch(f"/api/v1/transactions/{user1_transaction.id}",
                               json={"amount_minor": 999999},
                               headers={"Authorization": f"Bearer {user2_token}"})
        assert response.status_code == 404
        
        # User 2 tries to delete
        response = client.delete(f"/api/v1/transactions/{user1_transaction.id}",
                                headers={"Authorization": f"Bearer {user2_token}"})
        assert response.status_code == 404
    
    def test_all_tables_isolation(self, client, user1_token, user2_token):
        tables = ['accounts', 'categories', 'budgets', 'goals', 'recurring_payments', 'receipts', 'notifications']
        for table in tables:
            # Create as user1, verify user2 cannot access
            pass
    
    def test_expired_token_rejected(self, client, expired_token):
        response = client.get("/api/v1/transactions", headers={"Authorization": f"Bearer {expired_token}"})
        assert response.status_code == 401
    
    def test_invalid_token_rejected(self, client):
        response = client.get("/api/v1/transactions", headers={"Authorization": "Bearer invalid.token.here"})
        assert response.status_code == 401
    
    def test_no_token_rejected(self, client):
        response = client.get("/api/v1/transactions")
        assert response.status_code == 401
```

### 7.2 Authentication Testing
```python
# tests/security/test_auth.py
def test_password_requirements():
    # Min 8 chars, upper, lower, number, special
    
def test_rate_limit_login():
    # 5 attempts then lockout
    
def test_jwt_expiry():
    # Access token 15min, refresh 7 days
    
def test_refresh_token_rotation():
    # New refresh token issued each use
```

### 7.3 Input Validation Testing
```python
# tests/security/test_validation.py
def test_sql_injection_prevention():
    # All queries parameterized
    
def test_xss_prevention():
    # Output encoding, CSP headers
    
def test_file_upload_validation():
    # Type, size, magic bytes verification
    
def test_path_traversal_prevention():
    # File paths sanitized
```

### 7.4 AI/ML Security Testing
```python
# tests/security/test_ai_security.py
def test_prompt_injection_blocked():
    # Malicious prompts don't leak data or execute actions
    
def test_cross_user_data_leakage():
    # AI never sees another user's data
    
def test_llm_fallback():
    # App works when LLM unavailable
```

---

## 8. ML Model Testing

### 8.1 Categorization (Phase 8)
```python
# ml/categorization/test_evaluation.py
def test_baseline_performance():
    # Macro-F1 > 0.80
    # Per-class F1 > 0.70 for all categories
    
def test_confusion_matrix():
    # No category systematically confused with another
    
def test_confidence_calibration():
    # High confidence predictions actually accurate
    # Low confidence asks for confirmation
    
def test_prediction_latency():
    # < 50ms per prediction
    
def test_model_persistence():
    # Save/load pipeline preserves performance
```

### 8.2 Forecasting (Phase 9)
```python
# ml/forecasting/test_evaluation.py
def test_chronological_validation():
    # No future data in training
    # TimeSeriesSplit used correctly
    
def test_mae_rmse_documented():
    # MAE/RMSE reported with confidence intervals
    # Minimum history requirement stated
    
def test_forecast_unavailable_when_insufficient_data():
    # < 3 months history → clear unavailable state
    
def test_forecast_horizon():
    # 1-3 months ahead predictions
```

### 8.3 Anomaly Detection (Phase 9)
```python
# ml/anomaly/test_evaluation.py
def test_precision_recall_documented():
    # False positive rate < 10% target
    
def test_explanation_quality():
    # "3x your typical $50 at Amazon" format
    
def test_no_fraud_claims():
    # Output never says "fraud" - only "unusual for you"
```

### 8.4 OCR (Phase 11)
```python
# ml/ocr/test_evaluation.py
def test_field_accuracy():
    # Merchant > 80%, Date > 85%, Total > 90%
    
def test_confidence_scores_calibrated():
    # High confidence = high accuracy
```

---

## 9. Performance Testing

### 9.1 API Load Testing (Locust/k6)
```python
# tests/performance/locustfile.py
from locust import HttpUser, task, between

class APIUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        self.login()
    
    @task(3)
    def view_dashboard(self):
        self.client.get("/api/v1/dashboard/summary", headers=self.auth_headers)
    
    @task(2)
    def list_transactions(self):
        self.client.get("/api/v1/transactions?limit=20", headers=self.auth_headers)
    
    @task(1)
    def create_transaction(self):
        self.client.post("/api/v1/transactions", json={...}, headers=self.auth_headers)
```

### 9.2 Targets (NFR-PERF)
| Metric | Target |
|--------|--------|
| Simple API (GET single) | P95 < 200ms |
| Complex API (reports) | P95 < 500ms |
| Dashboard load | < 2s |
| Mobile quick-add | < 1s |
| DB query (indexed) | < 50ms |
| ML inference | < 50ms |

---

## 10. Regression Testing

### 10.1 CI Pipeline
```yaml
# .github/workflows/ci.yml
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Backend tests
        run: |
          cd backend
          pip install -r requirements-dev.txt
          pytest tests/ -v --cov=app --cov-report=xml
      - name: Frontend tests
        run: |
          cd apps/web
          npm ci
          npm run test -- --coverage
      - name: Mobile tests
        run: |
          cd mobile
          npm ci
          npm test
      - name: Security tests
        run: |
          cd backend
          pytest tests/security/ -v
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

### 10.2 Pre-Merge Checks
- All tests pass
- Coverage thresholds met
- No linting errors
- Type checking passes
- Security scan passes

---

## 11. Test Data Management

### 11.1 Fixtures (Pytest)
```python
# backend/tests/conftest.py
@pytest.fixture
async def test_user(db_session):
    user = await create_user(db_session, email="test@example.com")
    yield user
    await cleanup_user(db_session, user.id)

@pytest.fixture
async def test_account(db_session, test_user):
    account = await create_account(db_session, user_id=test_user.id, name="Test Cash")
    yield account

@pytest.fixture
def auth_headers(test_user):
    token = create_access_token(test_user.id)
    return {"Authorization": f"Bearer {token}"}
```

### 11.2 Synthetic Data for Demo
- Realistic but fake transactions
- Covers all categories, account types, date ranges
- Used for demo video and staging

---

## 12. Test Reporting

### 12.1 Phase Test Report Template
```
## Phase X Test Report

### Test Summary
- Unit Tests: X passed, Y failed
- Integration Tests: X passed, Y failed
- API Tests: X passed, Y failed
- Frontend Tests: X passed, Y failed
- Security Tests: X passed, Y failed
- ML Tests: X passed, Y failed

### Coverage
- Backend: XX%
- Frontend: XX%
- Critical paths: 100%

### Failed Tests
- Test name: Expected / Actual / Root cause

### Performance
- API P95: XXXms (target: <200ms)
- Dashboard load: X.Xs (target: <2s)

### Security
- RLS isolation: Verified
- Auth flows: Verified
- Input validation: Verified

### Sign-off
- [ ] All tests passing
- [ ] Coverage targets met
- [ ] No critical issues
- [ ] Ready for phase completion
```

---

## 13. Test Maintenance

### 13.1 Principles
- Tests are **first-class code** - maintain with same care
- Flaky tests fixed immediately or quarantined
- Test data isolated - no shared state
- Tests fast - unit < 100ms, integration < 1s

### 13.2 Adding Tests for New Features
1. Write unit tests for business logic
2. Write integration tests for API endpoints
3. Write frontend tests for new components
4. Add to CI pipeline
5. Update traceability matrix

---

*This testing documentation evolves with each phase. Update as new test patterns emerge.*
---

## Remediation-build verification

The current backend suite is run with `python -m pytest -q` from `backend/`. It includes nine API integration tests using isolated SQLite test storage. Frontend commands are `npm run lint`, `npm run typecheck`, `npm test` and `npm run build` from `apps/web/`. The uploaded dependency tree was platform-specific; install dependencies with `npm ci` on the target operating system before running Vitest and Vite build. Real PostgreSQL RLS and provider tests are separate external acceptance gates, not simulated by the SQLite test suite.
