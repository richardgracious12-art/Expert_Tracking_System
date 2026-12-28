# SmartSpend AI - API Documentation

## 1. Overview

This document describes the REST API for SmartSpend AI. The API follows RESTful conventions with JSON request/response bodies.

### Base URLs
| Environment | URL |
|-------------|-----|
| Local | `http://localhost:8000/api/v1` |
| Staging | `https://api-staging.smartspend.ai/api/v1` |
| Production | `https://api.smartspend.ai/api/v1` |

### Authentication
All endpoints (except auth) require a valid JWT in the Authorization header:
```
Authorization: Bearer <access_token>
```

Tokens are obtained from Supabase Auth via the `/auth/login` endpoint or Supabase client libraries.

### Versioning
API version in URL path: `/api/v1/`
Breaking changes will result in `/api/v2/`

### Content Type
```
Content-Type: application/json
Accept: application/json
```

---

## 2. Error Responses

### Standard Error Format
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description",
    "details": [
      { "field": "field_name", "message": "Specific validation error" }
    ]
  }
}
```

### HTTP Status Codes
| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 422 | Validation Error |
| 429 | Rate Limited |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

### Common Error Codes
| Code | Description |
|------|-------------|
| `VALIDATION_ERROR` | Request body validation failed |
| `UNAUTHORIZED` | Missing or invalid token |
| `FORBIDDEN` | Token valid but insufficient permissions |
| `NOT_FOUND` | Resource not found |
| `CONFLICT` | Resource already exists |
| `RATE_LIMITED` | Too many requests |
| `INTERNAL_ERROR` | Unexpected server error |

---

## 3. Pagination

List endpoints support cursor-based pagination:

### Request
```
GET /api/v1/transactions?limit=20&cursor=abc123
```

### Response
```json
{
  "items": [...],
  "next_cursor": "def456",
  "has_more": true,
  "total_count": 150
}
```

### Parameters
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | integer | 20 | Items per page (max 100) |
| `cursor` | string | - | Opaque cursor for next page |
| `sort` | string | `-date` | Sort field (prefix `-` for desc) |

---

## 4. Filtering & Search

Common filter parameters:
```
GET /api/v1/transactions?
  date_from=2024-01-01&
  date_to=2024-01-31&
  category_id=uuid&
  account_id=uuid&
  type=expense&
  min_amount=1000&
  max_amount=50000&
  search=coffee
```

---

## 5. Endpoints

### 5.1 Authentication

#### Register User
```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "full_name": "John Doe"
}
```

**Response (201)**
```json
{
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "full_name": "John Doe",
    "created_at": "2024-01-15T10:30:00Z"
  },
  "session": {
    "access_token": "jwt...",
    "refresh_token": "jwt...",
    "expires_in": 900
  }
}
```

#### Login
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Response (200)** - Same as register

#### Refresh Token
```http
POST /api/v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "jwt..."
}
```

**Response (200)**
```json
{
  "access_token": "jwt...",
  "refresh_token": "jwt...",
  "expires_in": 900
}
```

#### Logout
```http
POST /api/v1/auth/logout
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "refresh_token": "jwt..."
}
```

**Response (200)**
```json
{ "message": "Logged out successfully" }
```

#### Request Password Reset
```http
POST /api/v1/auth/password-reset
Content-Type: application/json

{
  "email": "user@example.com"
}
```

**Response (200)**
```json
{ "message": "If the email exists, a reset link has been sent" }
```

#### Get Current User
```http
GET /api/v1/users/me
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "full_name": "John Doe",
  "preferred_currency": "USD",
  "locale": "en-US",
  "month_start_day": 1,
  "notification_settings": {
    "budget_warnings": true,
    "recurring_reminders": true,
    "goal_milestones": true,
    "anomaly_alerts": true,
    "email_enabled": false,
    "push_enabled": false
  },
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

#### Update Profile
```http
PATCH /api/v1/users/me
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "full_name": "John Smith",
  "preferred_currency": "EUR",
  "locale": "de-DE",
  "month_start_day": 15,
  "notification_settings": {
    "budget_warnings": true,
    "email_enabled": true
  }
}
```

**Response (200)** - Updated user object

#### Delete Account
```http
DELETE /api/v1/users/me
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "password": "SecurePass123!",
  "confirm": true
}
```

**Response (200)**
```json
{ "message": "Account deleted successfully" }
```

---

### 5.2 Accounts

#### List Accounts
```http
GET /api/v1/accounts?include_archived=false
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    {
      "id": "uuid",
      "name": "Main Checking",
      "type": "bank",
      "currency": "USD",
      "balance_minor": 500000,
      "is_archived": false,
      "display_order": 0,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ],
  "next_cursor": null,
  "has_more": false,
  "total_count": 3
}
```

#### Create Account
```http
POST /api/v1/accounts
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Cash Wallet",
  "type": "cash",
  "currency": "USD",
  "balance_minor": 10000,
  "display_order": 2
}
```

**Response (201)** - Created account object

#### Get Account
```http
GET /api/v1/accounts/{id}
Authorization: Bearer <access_token>
```

**Response (200)** - Account object

#### Update Account
```http
PATCH /api/v1/accounts/{id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Updated Name",
  "balance_minor": 550000,
  "is_archived": true,
  "display_order": 1
}
```

**Response (200)** - Updated account object

#### Delete Account
```http
DELETE /api/v1/accounts/{id}
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{ "message": "Account archived" }
```
Note: Accounts with transactions are archived, not hard deleted.

---

### 5.3 Categories

#### List Categories
```http
GET /api/v1/categories?type=expense&include_system=true
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    {
      "id": "uuid",
      "user_id": null,
      "parent_id": null,
      "name": "Food & Dining",
      "icon": "utensils",
      "color": "#EF4444",
      "type": "expense",
      "is_system": true,
      "display_order": 1,
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-01T00:00:00Z"
    }
  ],
  "total_count": 15
}
```

#### Create Category
```http
POST /api/v1/categories
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Custom Category",
  "icon": "star",
  "color": "#8B5CF6",
  "type": "expense",
  "parent_id": "uuid"  // Optional, for subcategories
}
```

**Response (201)** - Created category object

#### Update Category
```http
PATCH /api/v1/categories/{id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Updated Name",
  "color": "#FF0000"
}
```

**Response (200)** - Updated category object

#### Delete Category
```http
DELETE /api/v1/categories/{id}
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{ "message": "Category deleted" }
```
Note: Cannot delete system categories or categories with transactions.

---

### 5.4 Transactions

#### List Transactions
```http
GET /api/v1/transactions?
  limit=20&
  cursor=abc&
  date_from=2024-01-01&
  date_to=2024-01-31&
  category_id=uuid&
  account_id=uuid&
  type=expense&
  min_amount=1000&
  max_amount=50000&
  search=coffee&
  sort=-date
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    {
      "id": "uuid",
      "account_id": "uuid",
      "account_name": "Cash",
      "category_id": "uuid",
      "category_name": "Food & Dining",
      "category_color": "#EF4444",
      "category_icon": "utensils",
      "amount_minor": 2500,
      "currency": "USD",
      "type": "expense",
      "date": "2024-01-15",
      "description": "Coffee",
      "merchant": "Starbucks",
      "payment_method": "card",
      "notes": "Meeting with client",
      "receipt_id": null,
      "ml_category_suggested": null,
      "ml_confidence": null,
      "user_corrected": false,
      "is_recurring": false,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ],
  "next_cursor": "def",
  "has_more": true,
  "total_count": 42
}
```

#### Create Transaction
```http
POST /api/v1/transactions
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "account_id": "uuid",
  "category_id": "uuid",
  "amount_minor": 2500,
  "currency": "USD",
  "type": "expense",
  "date": "2024-01-15",
  "description": "Coffee",
  "merchant": "Starbucks",
  "payment_method": "card",
  "notes": "Meeting with client"
}
```

**Response (201)** - Created transaction object

#### Create Transfer
```http
POST /api/v1/transactions/transfer
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "from_account_id": "uuid",
  "to_account_id": "uuid",
  "amount_minor": 100000,
  "currency": "USD",
  "date": "2024-01-15",
  "description": "Transfer to savings",
  "notes": "Monthly savings"
}
```

**Response (201)**
```json
{
  "outgoing": { ...transaction... },  // type: transfer
  "incoming": { ...transaction... }   // type: transfer
}
```

#### Create Refund
```http
POST /api/v1/transactions/refund
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "original_transaction_id": "uuid",
  "amount_minor": 2500,
  "currency": "USD",
  "date": "2024-01-16",
  "description": "Refund for coffee",
  "notes": "Wrong order"
}
```

**Response (201)** - Created refund transaction object

#### Get Transaction
```http
GET /api/v1/transactions/{id}
Authorization: Bearer <access_token>
```

**Response (200)** - Transaction object

#### Update Transaction
```http
PATCH /api/v1/transactions/{id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "amount_minor": 3000,
  "description": "Updated description",
  "category_id": "uuid"
}
```

**Response (200)** - Updated transaction object

#### Delete Transaction
```http
DELETE /api/v1/transactions/{id}
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{ "message": "Transaction deleted" }
```

#### Get Recent Transactions
```http
GET /api/v1/transactions/recent?limit=10
Authorization: Bearer <access_token>
```

**Response (200)** - List of recent transactions

---

### 5.5 Budgets

#### List Budgets
```http
GET /api/v1/budgets?period=monthly&active_only=true
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    {
      "id": "uuid",
      "category_id": null,
      "category_name": null,
      "name": "Monthly Budget",
      "amount_minor": 300000,
      "currency": "USD",
      "period": "monthly",
      "start_date": "2024-01-01",
      "end_date": null,
      "warning_thresholds": [50, 75, 90],
      "spent_minor": 205000,
      "remaining_minor": 95000,
      "percentage_used": 68.33,
      "is_over_budget": false,
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-01T00:00:00Z"
    }
  ],
  "total_count": 5
}
```

#### Create Budget
```http
POST /api/v1/budgets
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "category_id": "uuid",  // Optional, null = overall budget
  "name": "Food Budget",
  "amount_minor": 50000,
  "currency": "USD",
  "period": "monthly",
  "start_date": "2024-01-01",
  "end_date": null,
  "warning_thresholds": [50, 75, 90]
}
```

**Response (201)** - Created budget object

#### Get Budget Progress
```http
GET /api/v1/budgets/{id}/progress
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "budget_id": "uuid",
  "budget_amount_minor": 50000,
  "spent_minor": 35000,
  "remaining_minor": 15000,
  "percentage_used": 70.0,
  "days_elapsed": 15,
  "days_remaining": 16,
  "daily_average": 2333,
  "projected_total": 70000,
  "status": "warning"  // ok, warning, exceeded
}
```

#### Update Budget
```http
PATCH /api/v1/budgets/{id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "amount_minor": 60000,
  "warning_thresholds": [50, 75, 90]
}
```

**Response (200)** - Updated budget object

#### Delete Budget
```http
DELETE /api/v1/budgets/{id}
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{ "message": "Budget deleted" }
```

---

### 5.6 Goals

#### List Goals
```http
GET /api/v1/goals
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    {
      "id": "uuid",
      "title": "Vacation Fund",
      "target_amount_minor": 500000,
      "current_amount_minor": 150000,
      "currency": "USD",
      "target_date": "2024-12-31",
      "account_id": "uuid",
      "progress_percentage": 30.0,
      "monthly_contribution_needed": 38889,
      "days_remaining": 350,
      "is_on_track": true,
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-01T00:00:00Z"
    }
  ],
  "total_count": 3
}
```

#### Create Goal
```http
POST /api/v1/goals
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "title": "Emergency Fund",
  "target_amount_minor": 1000000,
  "currency": "USD",
  "target_date": "2025-06-30",
  "account_id": "uuid"
}
```

**Response (201)** - Created goal object

#### Get Goal
```http
GET /api/v1/goals/{id}
Authorization: Bearer <access_token>
```

**Response (200)** - Goal object with progress details

#### Update Goal
```http
PATCH /api/v1/goals/{id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "current_amount_minor": 200000,
  "target_date": "2025-12-31"
}
```

**Response (200)** - Updated goal object

#### Delete Goal
```http
DELETE /api/v1/goals/{id}
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{ "message": "Goal deleted" }
```

---

### 5.7 Reports

#### Dashboard Summary
```http
GET /api/v1/reports/summary?
  date_from=2024-01-01&
  date_to=2024-01-31
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "period": { "from": "2024-01-01", "to": "2024-01-31" },
  "income_minor": 500000,
  "expense_minor": 234000,
  "net_minor": 266000,
  "transaction_count": 42,
  "income_by_category": [
    { "category_id": "uuid", "name": "Salary", "amount_minor": 450000, "count": 2 },
    { "category_id": "uuid", "name": "Freelance", "amount_minor": 50000, "count": 1 }
  ],
  "expense_by_category": [
    { "category_id": "uuid", "name": "Food & Dining", "amount_minor": 80000, "count": 12 },
    { "category_id": "uuid", "name": "Transportation", "amount_minor": 45000, "count": 8 }
  ],
  "top_merchants": [
    { "merchant": "Starbucks", "amount_minor": 25000, "count": 10 },
    { "merchant": "Uber", "amount_minor": 18000, "count": 5 }
  ]
}
```

#### Category Breakdown
```http
GET /api/v1/reports/category?
  date_from=2024-01-01&
  date_to=2024-01-31&
  type=expense
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    { "category_id": "uuid", "name": "Food & Dining", "color": "#EF4444", "icon": "utensils", "amount_minor": 80000, "count": 12, "percentage": 34.2 }
  ],
  "total_minor": 234000
}
```

#### Spending Trend
```http
GET /api/v1/reports/trend?
  date_from=2023-01-01&
  date_to=2024-01-31&
  interval=month
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "interval": "month",
  "data": [
    { "period": "2023-01", "income_minor": 450000, "expense_minor": 200000, "net_minor": 250000 },
    { "period": "2023-02", "income_minor": 480000, "expense_minor": 220000, "net_minor": 260000 }
  ]
}
```

#### Monthly Summary Report
```http
GET /api/v1/reports/monthly/2024/01
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "month": "2024-01",
  "income_minor": 500000,
  "expense_minor": 234000,
  "net_minor": 266000,
  "category_breakdown": [...],
  "top_merchants": [...],
  "budget_performance": [...],
  "goal_progress": [...],
  "comparison_previous_month": {
    "income_change_pct": 5.2,
    "expense_change_pct": -3.1
  }
}
```

#### Export Transactions (CSV)
```http
GET /api/v1/reports/export/transactions?
  date_from=2024-01-01&
  date_to=2024-01-31
Authorization: Bearer <access_token>
```

**Response (200)** - CSV file download
```
Content-Type: text/csv
Content-Disposition: attachment; filename="transactions_2024-01.csv"

date,type,amount,currency,category,account,description,merchant,notes
2024-01-15,expense,25.00,USD,Food & Dining,Cash,Coffee,Starbucks,
2024-01-15,income,3000.00,USD,Salary,Checking,January Salary,Employer Inc,
```

#### Export Report (CSV)
```http
GET /api/v1/reports/export/monthly/2024/01
Authorization: Bearer <access_token>
```

**Response (200)** - CSV file download

---

### 5.8 Recurring Payments

#### List Recurring Payments
```http
GET /api/v1/recurring?status=active
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    {
      "id": "uuid",
      "merchant": "Netflix",
      "amount_minor": 1599,
      "currency": "USD",
      "category_id": "uuid",
      "category_name": "Entertainment",
      "account_id": "uuid",
      "frequency": "monthly",
      "day_of_month": 15,
      "start_date": "2023-01-15",
      "end_date": null,
      "next_expected_date": "2024-02-15",
      "status": "active",
      "confidence": 0.95,
      "created_at": "2023-01-20T10:00:00Z",
      "updated_at": "2024-01-15T10:00:00Z"
    }
  ],
  "total_count": 3
}
```

#### Confirm Recurring Payment
```http
POST /api/v1/recurring/{id}/confirm
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "category_id": "uuid",
  "account_id": "uuid"
}
```

**Response (200)** - Confirmed recurring payment object

#### Dismiss Recurring Suggestion
```http
POST /api/v1/recurring/{id}/dismiss
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{ "message": "Recurring payment dismissed" }
```

#### Pause/Resume Recurring
```http
PATCH /api/v1/recurring/{id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "status": "paused"  // or "active", "cancelled"
}
```

**Response (200)** - Updated recurring payment object

---

### 5.9 Statement Import

#### Preview Import
```http
POST /api/v1/import/preview
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

file: <CSV file>
```

**Response (200)**
```json
{
  "preview_id": "uuid",
  "total_rows": 50,
  "valid_rows": 45,
  "invalid_rows": 5,
  "duplicate_rows": 3,
  "columns_detected": ["date", "description", "amount", "type"],
  "suggested_mapping": {
    "date": "Date",
    "description": "Description",
    "amount": "Amount",
    "type": "Type"
  },
  "sample_rows": [
    { "row": 1, "data": { "Date": "2024-01-15", "Description": "Coffee", "Amount": "-25.00", "Type": "expense" }, "valid": true },
    { "row": 2, "data": { "Date": "2024-01-15", "Description": "Salary", "Amount": "3000.00", "Type": "income" }, "valid": true }
  ],
  "duplicates": [
    { "row": 10, "matches_existing": "uuid", "reason": "Same date, amount, description" }
  ]
}
```

#### Confirm Import
```http
POST /api/v1/import/confirm
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "preview_id": "uuid",
  "column_mapping": {
    "date": "Date",
    "description": "Description",
    "amount": "Amount",
    "type": "Type",
    "category": "Category",
    "account": "Account"
  },
  "skip_duplicates": true,
  "default_category_id": "uuid",
  "default_account_id": "uuid"
}
```

**Response (200)**
```json
{
  "imported": 42,
  "skipped_duplicates": 3,
  "errors": 0,
  "transaction_ids": ["uuid1", "uuid2", ...]
}
```

#### Get Import Template
```http
GET /api/v1/import/template
Authorization: Bearer <access_token>
```

**Response (200)** - CSV template file

---

### 5.10 OCR Receipt Scanner

#### Upload Receipt
```http
POST /api/v1/ocr/upload
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

file: <image file>
```

**Response (201)**
```json
{
  "receipt_id": "uuid",
  "status": "processing",
  "message": "Receipt uploaded, processing started"
}
```

#### Get Receipt Status
```http
GET /api/v1/ocr/{receipt_id}
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "id": "uuid",
  "status": "completed",
  "file_path": "receipts/user_id/uuid.jpg",
  "ocr_engine": "easyocr",
  "extracted_merchant": "Starbucks",
  "extracted_date": "2024-01-15",
  "extracted_total_minor": 1250,
  "extracted_tax_minor": 105,
  "extracted_items": [
    { "name": "Latte", "price_minor": 650, "quantity": 1 },
    { "name": "Croissant", "price_minor": 400, "quantity": 1 }
  ],
  "confidence_scores": {
    "merchant": 0.92,
    "date": 0.88,
    "total": 0.95,
    "items": 0.75
  },
  "suggested_category_id": "uuid",
  "suggested_category_confidence": 0.89,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:05Z"
}
```

#### Confirm OCR Draft
```http
POST /api/v1/ocr/{receipt_id}/confirm
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "merchant": "Starbucks",
  "date": "2024-01-15",
  "amount_minor": 1250,
  "category_id": "uuid",
  "account_id": "uuid",
  "payment_method": "card",
  "notes": "Coffee meeting"
}
```

**Response (201)** - Created transaction object

---

### 5.11 ML Categorization

#### Predict Category
```http
POST /api/v1/ml/categorize
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "description": "Coffee at Starbucks",
  "amount_minor": 2500,
  "merchant": "Starbucks"
}
```

**Response (200)**
```json
{
  "category_id": "uuid",
  "category_name": "Food & Dining",
  "confidence": 0.92,
  "needs_confirmation": false,
  "alternatives": [
    { "category_id": "uuid", "name": "Shopping", "confidence": 0.05 }
  ]
}
```

#### Submit Correction Feedback
```http
POST /api/v1/ml/categorize/feedback
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "description": "Coffee at Starbucks",
  "correct_category_id": "uuid",
  "predicted_category_id": "uuid"
}
```

**Response (200)**
```json
{ "message": "Feedback recorded" }
```

---

### 5.12 ML Forecasting

#### Get Forecast
```http
GET /api/v1/ml/forecast?horizon_months=3
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "horizon_months": 3,
  "minimum_history_months": 3,
  "has_sufficient_data": true,
  "forecasts": [
    { "month": "2024-02", "predicted_minor": 245000, "lower_bound_minor": 220000, "upper_bound_minor": 270000 },
    { "month": "2024-03", "predicted_minor": 250000, "lower_bound_minor": 225000, "upper_bound_minor": 275000 },
    { "month": "2024-04", "predicted_minor": 248000, "lower_bound_minor": 223000, "upper_bound_minor": 273000 }
  ],
  "model_info": {
    "type": "prophet",
    "mae": 15000,
    "rmse": 20000,
    "last_trained": "2024-01-15T00:00:00Z"
  }
}
```

---

### 5.13 ML Anomaly Detection

#### Get Anomalies
```http
GET /api/v1/ml/anomalies?date_from=2024-01-01&limit=20
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    {
      "transaction_id": "uuid",
      "date": "2024-01-15",
      "merchant": "Electronics Store",
      "amount_minor": 50000,
      "category_name": "Shopping",
      "anomaly_score": 0.92,
      "reason": "Amount is 5x your typical $100 at Electronics Store",
      "type": "amount_spike"
    }
  ],
  "total_count": 2
}
```

---

### 5.14 AI Assistant

#### Chat
```http
POST /api/v1/ai/chat
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "question": "How much did I spend on food last month?",
  "context": {}  // Optional additional context
}
```

**Response (200)**
```json
{
  "answer": "You spent $800 on Food & Dining last month (January 2024), which is 34% of your total expenses. This is 15% more than December 2023 ($695). Your top merchant was Starbucks at $250.",
  "sources": [
    { "type": "category_total", "category": "Food & Dining", "amount_minor": 80000, "period": "2024-01" },
    { "type": "comparison", "period_a": "2024-01", "period_b": "2023-12", "change_pct": 15.1 }
  ],
  "date_range": "2024-01-01 to 2024-01-31",
  "confidence": 1.0,
  "is_estimate": false,
  "suggestions": [
    "Your Food budget is at 80% - consider cooking at home more",
    "You have 3 recurring coffee subscriptions - review if all needed"
  ]
}
```

#### Get Insight Cards
```http
GET /api/v1/ai/insights
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "insights": [
    {
      "id": "uuid",
      "type": "budget_warning",
      "title": "Food Budget at 80%",
      "message": "You've spent $400 of your $500 monthly food budget",
      "severity": "warning",
      "action_url": "/budgets/uuid",
      "created_at": "2024-01-20T10:00:00Z"
    },
    {
      "id": "uuid",
      "type": "anomaly",
      "title": "Unusual Transaction Detected",
      "message": "$500 at Electronics Store - 5x your typical spend",
      "severity": "info",
      "action_url": "/transactions/uuid",
      "created_at": "2024-01-18T15:30:00Z"
    }
  ]
}
```

---

### 5.15 Notifications

#### List Notifications
```http
GET /api/v1/notifications?unread_only=false&limit=20
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{
  "items": [
    {
      "id": "uuid",
      "type": "budget_warning",
      "title": "Budget Warning",
      "message": "Food & Dining budget is 85% used",
      "data": { "budget_id": "uuid", "percentage": 85 },
      "read_at": null,
      "created_at": "2024-01-20T10:00:00Z"
    }
  ],
  "unread_count": 3,
  "total_count": 15
}
```

#### Mark as Read
```http
PATCH /api/v1/notifications/{id}/read
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{ "message": "Notification marked as read" }
```

#### Mark All as Read
```http
POST /api/v1/notifications/read-all
Authorization: Bearer <access_token>
```

**Response (200)**
```json
{ "message": "All notifications marked as read" }
```

---

## 6. Webhooks (Future)

For future integrations (bank sync, etc.):
```http
POST /api/v1/webhooks/{provider}
```

---

## 7. Rate Limits

| Endpoint Category | Limit |
|-------------------|-------|
| Auth (login/register) | 5/min |
| Auth (refresh) | 10/min |
| Transactions CRUD | 60/min |
| Reports | 30/min |
| ML Categorize | 20/min |
| ML Forecast/Anomaly | 10/min |
| AI Chat | 20/min |
| OCR Upload | 10/min |
| Import | 5/min |

Exceeding limits returns 429 with `Retry-After` header.

---

## 8. SDKs & Client Libraries

### TypeScript/JavaScript
```bash
# Generated from OpenAPI spec
npm install @smartspend/api-client
```

```typescript
import { SmartSpendClient } from '@smartspend/api-client';

const client = new SmartSpendClient({
  baseUrl: 'https://api.smartspend.ai/api/v1',
  getToken: () => localStorage.getItem('access_token')
});

const transactions = await client.transactions.list({ limit: 20 });
```

### Python
```bash
pip install smartspend-api
```

```python
from smartspend import SmartSpendClient

client = SmartSpendClient(token="jwt...")
transactions = client.transactions.list(limit=20)
```

---

## 9. OpenAPI Specification

Full OpenAPI 3.0 spec available at:
- Development: `http://localhost:8000/openapi.json`
- Production: `https://api.smartspend.ai/openapi.json`

Swagger UI:
- Development: `http://localhost:8000/docs`
- Production: `https://api.smartspend.ai/docs`

---

*This API documentation is generated from code and updated with each release.*
---

## Current remediation-build API

The running FastAPI OpenAPI document at `/docs` is authoritative for the current local implementation.

### Authentication

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`
- `GET /auth/session`
- `POST /auth/password-reset-request`
- `POST /auth/password-reset-confirm`
- `POST /auth/google-oauth/init`
- `POST /auth/supabase/exchange`

### Profile

- `GET /user/profile`
- `PATCH /user/profile`
- `POST /user/password-change`

### Accounts

- `GET /accounts/`
- `POST /accounts/`
- `GET /accounts/{account_id}`
- `PATCH /accounts/{account_id}`
- `DELETE /accounts/{account_id}` (archive)

### Categories

- `GET /categories/`
- `POST /categories/`
- `PATCH /categories/{category_id}`
- `DELETE /categories/{category_id}` (archive)

### Transactions and reports

- `GET /transactions/` (pagination, search, type/account/category/date/amount filters, sort)
- `POST /transactions/`
- `GET /transactions/balances`
- `GET /transactions/{transaction_id}`
- `PATCH /transactions/{transaction_id}`
- `DELETE /transactions/{transaction_id}` (soft delete)
- `GET /reports/category-totals` (refund-adjusted net expense)

The current backend uses a local SQLAlchemy/SQLite development schema. Do not assume that the existing Supabase SQL schema is already aligned with these ORM models; see `PHASE_0-4_REMEDIATION_STATUS.md`.


## Phase 6 — Reports and transaction data exchange

All Phase 6 endpoints require the normal authenticated bearer token and scope reads/writes to the authenticated user.

### `GET /phase6/reports/summary`
Query parameters: `start_date` and `end_date` (ISO `YYYY-MM-DD`).
Returns income, expenses, net cash flow, transaction count, category spending, monthly trend and account activity. Transfers are excluded; refunds offset expenses.

### `GET /phase6/transactions/export.csv`
Downloads the authenticated user's transaction history as UTF-8 CSV.

### `POST /phase6/transactions/import`
Multipart field: `file` (CSV, max 5 MB).
Required columns: `date,type,amount,account_id,description`.
Optional columns: `currency,category_id,merchant,payment_method`.
Only income and expense rows are accepted. Account and category ownership are checked; exact duplicate fingerprints are skipped. Response includes imported, duplicates_skipped and row-level errors.
