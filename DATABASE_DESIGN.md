# SmartSpend AI - Database Design

## 1. Overview

This document describes the PostgreSQL database schema for SmartSpend AI, designed for Supabase with Row Level Security (RLS) as the primary access control mechanism.

## 2. Design Principles

1. **User Data Isolation**: Every user-owned table has `user_id` foreign key to `profiles` with RLS policies
2. **UUID Primary Keys**: All tables use UUIDs for global uniqueness and security
3. **Decimal-Safe Money**: Amounts stored as `BIGINT` minor units (cents) to avoid floating-point errors
4. **Audit Trail**: `created_at` and `updated_at` timestamps on all tables
5. **Soft Deletes**: Archive flags instead of hard deletes for financial records
6. **Referential Integrity**: Foreign keys with appropriate `ON DELETE` actions
7. **Constraints**: CHECK constraints for data validity at database level
8. **Indexes**: Strategic indexes for query performance
9. **Migrations**: All schema changes via versioned migrations

## 3. Entity Relationship Diagram

```
┌─────────────┐       ┌─────────────┐       ┌──────────────────┐
│  profiles   │       │  accounts   │       │  categories      │
├─────────────┤       ├─────────────┤       ├──────────────────┤
│ id (PK)     │◄──────│ user_id (FK)│       │ id (PK)          │
│ full_name   │       │ id (PK)     │       │ user_id (FK, NULL)│
│ currency    │       │ name        │       │ parent_id (FK)   │
│ locale      │       │ type        │       │ name             │
│ month_start │       │ currency    │       │ icon, color      │
│ settings    │       │ balance     │       │ type             │
└─────────────┘       │ is_archived │       │ is_system        │
                      └──────┬──────┘       └────────┬─────────┘
                             │                       │
                             │                       │
              ┌──────────────┼──────────────┐        │
              ▼              ▼              ▼        ▼
       ┌─────────────────────────────────────────────────────┐
       │                  transactions                        │
       ├─────────────────────────────────────────────────────┤
       │ id (PK)          │ user_id (FK)     │ account_id (FK)│
       │ category_id (FK) │ amount_minor     │ currency       │
       │ type             │ date             │ description    │
       │ merchant         │ payment_method   │ notes          │
       │ receipt_id (FK)  │ transfer_pair_id │ refund_orig_id │
       │ ml_category_sugg │ ml_confidence    │ user_corrected │
       │ is_recurring     │ recurring_id (FK)│                │
       └─────────────────────────────────────────────────────┘
              ▲              ▲              ▲        ▲
              │              │              │        │
       ┌──────┴──────┐ ┌─────┴─────┐ ┌──────┴──┐ ┌──┴──────────┐
       │   budgets   │ │   goals   │ │receipts │ │ recurring   │
       ├─────────────┤ ├───────────┤ ├─────────┤ ├─────────────┤
       │ user_id (FK)│ │ user_id   │ │ user_id │ │ user_id (FK)│
       │ category_id │ │ account_id│ │ file_   │ │ merchant    │
       │ amount_minor│ │ target_   │ │ path    │ │ amount_minor│
       │ period      │ │ current_  │ │ ocr_    │ │ frequency   │
       │ thresholds  │ │ target_dt │ │ results │ │ next_exp_dt │
       └─────────────┘ └───────────┘ └─────────┘ └─────────────┘
```

## 4. Table Definitions

### 4.1 profiles (Extended User Profile)
```sql
CREATE TABLE profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT,
    preferred_currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (preferred_currency ~ '^[A-Z]{3}$'),
    locale TEXT NOT NULL DEFAULT 'en-US',
    month_start_day INT NOT NULL DEFAULT 1 CHECK (month_start_day BETWEEN 1 AND 28),
    notification_settings JSONB NOT NULL DEFAULT '{
        "budget_warnings": true,
        "recurring_reminders": true,
        "goal_milestones": true,
        "anomaly_alerts": true,
        "email_enabled": false,
        "push_enabled": false
    }'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Trigger to update updated_at
CREATE TRIGGER update_profiles_updated_at
    BEFORE UPDATE ON profiles
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- RLS
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own profile" ON profiles
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own profile" ON profiles
    FOR UPDATE USING (auth.uid() = id);

-- Index
CREATE INDEX idx_profiles_id ON profiles(id);  -- PK already indexed
```

### 4.2 accounts (Financial Accounts)
```sql
CREATE TABLE accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    name TEXT NOT NULL CHECK (char_length(name) BETWEEN 1 AND 100),
    type TEXT NOT NULL CHECK (type IN ('cash', 'bank', 'wallet', 'card', 'investment', 'loan', 'other')),
    currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    balance_minor BIGINT NOT NULL DEFAULT 0 CHECK (balance_minor >= -99999999999999),
    is_archived BOOLEAN NOT NULL DEFAULT FALSE,
    display_order INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    CONSTRAINT unique_account_name_per_user UNIQUE (user_id, name)
);

CREATE TRIGGER update_accounts_updated_at
    BEFORE UPDATE ON accounts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own accounts" ON accounts
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own accounts" ON accounts
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own accounts" ON accounts
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own accounts" ON accounts
    FOR DELETE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_accounts_user_id ON accounts(user_id);
CREATE INDEX idx_accounts_user_archived ON accounts(user_id, is_archived);
CREATE INDEX idx_accounts_display_order ON accounts(user_id, display_order);
```

### 4.3 categories (Transaction Categories)
```sql
CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES profiles(id) ON DELETE CASCADE,  -- NULL = system default
    parent_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    name TEXT NOT NULL CHECK (char_length(name) BETWEEN 1 AND 50),
    icon TEXT,  -- Lucide icon name or emoji
    color TEXT CHECK (color ~ '^#[0-9A-Fa-f]{6}$'),  -- Hex color
    type TEXT NOT NULL CHECK (type IN ('income', 'expense', 'both')),
    is_system BOOLEAN NOT NULL DEFAULT FALSE,
    display_order INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    CONSTRAINT unique_category_name_per_user UNIQUE (user_id, parent_id, name)
);

CREATE TRIGGER update_categories_updated_at
    BEFORE UPDATE ON categories
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE categories ENABLE ROW LEVEL SECURITY;

-- Users see system categories + their own
CREATE POLICY "Users can view system and own categories" ON categories
    FOR SELECT USING (user_id IS NULL OR auth.uid() = user_id);

CREATE POLICY "Users can insert own categories" ON categories
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own categories" ON categories
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own categories" ON categories
    FOR DELETE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_categories_user_id ON categories(user_id);
CREATE INDEX idx_categories_parent_id ON categories(parent_id);
CREATE INDEX idx_categories_type ON categories(type);
CREATE INDEX idx_categories_system ON categories(is_system) WHERE is_system = TRUE;
```

### 4.4 transactions (Core Financial Transactions)
```sql
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    account_id UUID NOT NULL REFERENCES accounts(id) ON DELETE RESTRICT,
    category_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    amount_minor BIGINT NOT NULL CHECK (amount_minor > 0 AND amount_minor <= 99999999999999),
    currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    type TEXT NOT NULL CHECK (type IN ('income', 'expense', 'transfer', 'refund')),
    date DATE NOT NULL CHECK (date >= '2000-01-01' AND date <= CURRENT_DATE + INTERVAL '1 day'),
    description TEXT CHECK (char_length(description) <= 500),
    merchant TEXT CHECK (char_length(merchant) <= 200),
    payment_method TEXT CHECK (char_length(payment_method) <= 50),
    notes TEXT CHECK (char_length(notes) <= 2000),
    receipt_id UUID REFERENCES receipts(id) ON DELETE SET NULL,
    transfer_pair_id UUID REFERENCES transactions(id) ON DELETE SET NULL,
    refund_original_id UUID REFERENCES transactions(id) ON DELETE SET NULL,
    ml_category_suggested UUID REFERENCES categories(id) ON DELETE SET NULL,
    ml_confidence DECIMAL(3,2) CHECK (ml_confidence >= 0 AND ml_confidence <= 1),
    user_corrected BOOLEAN NOT NULL DEFAULT FALSE,
    is_recurring BOOLEAN NOT NULL DEFAULT FALSE,
    recurring_id UUID REFERENCES recurring_payments(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Transfer validation: transfer_pair_id must reference opposite type
    CONSTRAINT valid_transfer_pair CHECK (
        type != 'transfer' OR 
        (transfer_pair_id IS NOT NULL AND 
         EXISTS (SELECT 1 FROM transactions t2 WHERE t2.id = transfer_pair_id AND t2.type = 'transfer'))
    ),
    
    -- Refund validation: refund_original_id must be expense
    CONSTRAINT valid_refund_original CHECK (
        type != 'refund' OR 
        (refund_original_id IS NOT NULL AND 
         EXISTS (SELECT 1 FROM transactions t2 WHERE t2.id = refund_original_id AND t2.type = 'expense'))
    )
);

CREATE TRIGGER update_transactions_updated_at
    BEFORE UPDATE ON transactions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own transactions" ON transactions
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own transactions" ON transactions
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own transactions" ON transactions
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own transactions" ON transactions
    FOR DELETE USING (auth.uid() = user_id);

-- Indexes for common query patterns
CREATE INDEX idx_transactions_user_date ON transactions(user_id, date DESC);
CREATE INDEX idx_transactions_user_category ON transactions(user_id, category_id);
CREATE INDEX idx_transactions_user_account ON transactions(user_id, account_id);
CREATE INDEX idx_transactions_user_type ON transactions(user_id, type);
CREATE INDEX idx_transactions_user_merchant ON transactions(user_id, merchant) WHERE merchant IS NOT NULL;
CREATE INDEX idx_transactions_date_range ON transactions(user_id, date) 
    WHERE date >= CURRENT_DATE - INTERVAL '2 years';
CREATE INDEX idx_transactions_transfer_pair ON transactions(transfer_pair_id) WHERE transfer_pair_id IS NOT NULL;
CREATE INDEX idx_transactions_recurring ON transactions(recurring_id) WHERE recurring_id IS NOT NULL;
CREATE INDEX idx_transactions_ml_suggested ON transactions(ml_category_suggested) WHERE ml_category_suggested IS NOT NULL;

-- Partial index for recent transactions (dashboard)
CREATE INDEX idx_transactions_recent ON transactions(user_id, date DESC) 
    WHERE date >= CURRENT_DATE - INTERVAL '3 months';
```

### 4.5 budgets (Budget Management)
```sql
CREATE TABLE budgets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id) ON DELETE CASCADE,  -- NULL = overall budget
    name TEXT CHECK (char_length(name) <= 100),
    amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
    currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    period TEXT NOT NULL CHECK (period IN ('daily', 'weekly', 'monthly', 'quarterly', 'yearly', 'custom')),
    start_date DATE NOT NULL,
    end_date DATE,  -- NULL = ongoing
    warning_thresholds INT[] NOT NULL DEFAULT ARRAY[50, 75, 90] CHECK (
        array_length(warning_thresholds, 1) > 0 AND 
        warning_thresholds @> ARRAY[0]::INT[] IS FALSE AND
        warning_thresholds @> ARRAY[100]::INT[] IS FALSE
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    CONSTRAINT valid_period_dates CHECK (end_date IS NULL OR end_date >= start_date),
    CONSTRAINT unique_overall_budget_per_period UNIQUE (user_id, category_id, period, start_date)
);

CREATE TRIGGER update_budgets_updated_at
    BEFORE UPDATE ON budgets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE budgets ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own budgets" ON budgets
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own budgets" ON budgets
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own budgets" ON budgets
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own budgets" ON budgets
    FOR DELETE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_budgets_user_id ON budgets(user_id);
CREATE INDEX idx_budgets_user_period ON budgets(user_id, period, start_date);
CREATE INDEX idx_budgets_user_category ON budgets(user_id, category_id);
CREATE INDEX idx_budgets_active ON budgets(user_id, start_date, end_date) 
    WHERE end_date IS NULL OR end_date >= CURRENT_DATE;
```

### 4.6 goals (Savings Goals)
```sql
CREATE TABLE goals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    title TEXT NOT NULL CHECK (char_length(title) BETWEEN 1 AND 100),
    target_amount_minor BIGINT NOT NULL CHECK (target_amount_minor > 0),
    current_amount_minor BIGINT NOT NULL DEFAULT 0 CHECK (current_amount_minor >= 0),
    currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    target_date DATE,
    account_id UUID REFERENCES accounts(id) ON DELETE SET NULL,  -- For auto-tracking
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    CONSTRAINT current_not_exceed_target CHECK (current_amount_minor <= target_amount_minor)
);

CREATE TRIGGER update_goals_updated_at
    BEFORE UPDATE ON goals
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE goals ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own goals" ON goals
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own goals" ON goals
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own goals" ON goals
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own goals" ON goals
    FOR DELETE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_goals_user_id ON goals(user_id);
CREATE INDEX idx_goals_user_target_date ON goals(user_id, target_date);
```

### 4.7 recurring_payments (Recurring Payment Detection & Management)
```sql
CREATE TABLE recurring_payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    merchant TEXT NOT NULL CHECK (char_length(merchant) BETWEEN 1 AND 200),
    amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
    currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    category_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    account_id UUID REFERENCES accounts(id) ON DELETE SET NULL,
    frequency TEXT NOT NULL CHECK (frequency IN ('daily', 'weekly', 'monthly', 'quarterly', 'yearly')),
    day_of_month INT CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_week INT CHECK (day_of_week BETWEEN 0 AND 6),  -- 0 = Sunday
    start_date DATE NOT NULL,
    end_date DATE,
    next_expected_date DATE NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'cancelled')),
    confidence DECIMAL(3,2) CHECK (confidence >= 0 AND confidence <= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    CONSTRAINT valid_day_of_month CHECK (
        frequency != 'monthly' OR day_of_month IS NOT NULL
    ),
    CONSTRAINT valid_day_of_week CHECK (
        frequency != 'weekly' OR day_of_week IS NOT NULL
    ),
    CONSTRAINT valid_end_date CHECK (end_date IS NULL OR end_date >= start_date)
);

CREATE TRIGGER update_recurring_payments_updated_at
    BEFORE UPDATE ON recurring_payments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE recurring_payments ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own recurring payments" ON recurring_payments
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own recurring payments" ON recurring_payments
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own recurring payments" ON recurring_payments
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own recurring payments" ON recurring_payments
    FOR DELETE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_recurring_user_status ON recurring_payments(user_id, status);
CREATE INDEX idx_recurring_next_expected ON recurring_payments(next_expected_date) 
    WHERE status = 'active';
CREATE INDEX idx_recurring_merchant ON recurring_payments(user_id, merchant);
```

### 4.8 receipts (OCR Receipt Processing)
```sql
CREATE TABLE receipts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,  -- Supabase Storage path
    file_size INT NOT NULL CHECK (file_size > 0 AND file_size <= 10485760),  -- Max 10MB
    mime_type TEXT NOT NULL CHECK (mime_type IN ('image/jpeg', 'image/png', 'image/webp', 'application/pdf')),
    ocr_engine TEXT CHECK (ocr_engine IN ('easyocr', 'paddleocr', 'tesseract')),
    ocr_raw_text TEXT,
    extracted_merchant TEXT,
    extracted_date DATE,
    extracted_total_minor BIGINT CHECK (extracted_total_minor > 0),
    extracted_tax_minor BIGINT CHECK (extracted_tax_minor >= 0),
    extracted_items JSONB,
    confidence_scores JSONB,  -- {"merchant": 0.95, "date": 0.87, "total": 0.92, "items": 0.78}
    status TEXT NOT NULL DEFAULT 'processing' CHECK (status IN ('processing', 'completed', 'failed', 'confirmed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER update_receipts_updated_at
    BEFORE UPDATE ON receipts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

ALTER TABLE receipts ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own receipts" ON receipts
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own receipts" ON receipts
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own receipts" ON receipts
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own receipts" ON receipts
    FOR DELETE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_receipts_user_id ON receipts(user_id);
CREATE INDEX idx_receipts_status ON receipts(user_id, status);
CREATE INDEX idx_receipts_created ON receipts(user_id, created_at DESC);
```

### 4.9 notifications (In-App Notifications)
```sql
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK (type IN (
        'budget_warning', 'budget_exceeded', 
        'recurring_due', 'recurring_upcoming',
        'goal_milestone', 'goal_completed',
        'anomaly_detected', 
        'import_complete', 'import_failed',
        'ocr_complete', 'ocr_failed'
    )),
    title TEXT NOT NULL CHECK (char_length(title) <= 100),
    message TEXT NOT NULL CHECK (char_length(message) <= 500),
    data JSONB,  -- Additional context (budget_id, goal_id, etc.)
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own notifications" ON notifications
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own notifications" ON notifications
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own notifications" ON notifications
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own notifications" ON notifications
    FOR DELETE USING (auth.uid() = user_id);

-- Indexes
CREATE INDEX idx_notifications_user_read ON notifications(user_id, read_at);
CREATE INDEX idx_notifications_user_created ON notifications(user_id, created_at DESC);
CREATE INDEX idx_notifications_unread ON notifications(user_id, created_at DESC) 
    WHERE read_at IS NULL;
```

## 5. Database Functions & Triggers

### 5.1 Updated At Trigger Function
```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
```

### 5.2 Budget Calculation Function
```sql
CREATE OR REPLACE FUNCTION calculate_budget_spent(
    p_budget_id UUID,
    p_user_id UUID
) RETURNS BIGINT AS $$
DECLARE
    v_spent BIGINT := 0;
    v_budget RECORD;
BEGIN
    SELECT * INTO v_budget FROM budgets WHERE id = p_budget_id AND user_id = p_user_id;
    
    IF NOT FOUND THEN
        RETURN 0;
    END IF;
    
    -- Calculate period start/end based on budget period
    -- This is simplified; real implementation handles all period types
    SELECT COALESCE(SUM(amount_minor), 0) INTO v_spent
    FROM transactions
    WHERE user_id = p_user_id
      AND type = 'expense'
      AND (v_budget.category_id IS NULL OR category_id = v_budget.category_id)
      AND date >= v_budget.start_date
      AND (v_budget.end_date IS NULL OR date <= v_budget.end_date);
    
    RETURN v_spent;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
```

### 5.3 Recurring Payment Next Date Calculation
```sql
CREATE OR REPLACE FUNCTION calculate_next_expected_date(
    p_frequency TEXT,
    p_start_date DATE,
    p_day_of_month INT,
    p_day_of_week INT,
    p_last_date DATE
) RETURNS DATE AS $$
DECLARE
    v_next DATE;
BEGIN
    CASE p_frequency
        WHEN 'daily' THEN v_next := p_last_date + INTERVAL '1 day';
        WHEN 'weekly' THEN v_next := p_last_date + INTERVAL '7 days';
        WHEN 'monthly' THEN
            v_next := date_trunc('month', p_last_date) + INTERVAL '1 month';
            v_next := v_next + (p_day_of_month - 1) * INTERVAL '1 day';
        WHEN 'quarterly' THEN
            v_next := date_trunc('quarter', p_last_date) + INTERVAL '3 months';
            v_next := v_next + (p_day_of_month - 1) * INTERVAL '1 day';
        WHEN 'yearly' THEN
            v_next := date_trunc('year', p_last_date) + INTERVAL '1 year';
            v_next := v_next + (p_day_of_month - 1) * INTERVAL '1 day';
        ELSE v_next := p_last_date + INTERVAL '1 month';
    END CASE;
    
    RETURN v_next;
END;
$$ LANGUAGE plpgsql;
```

## 6. Views for Common Queries

### 6.1 Monthly Summary View
```sql
CREATE VIEW monthly_summary AS
SELECT 
    t.user_id,
    date_trunc('month', t.date)::DATE AS month,
    SUM(CASE WHEN t.type = 'income' THEN t.amount_minor ELSE 0 END) AS income_minor,
    SUM(CASE WHEN t.type = 'expense' THEN t.amount_minor ELSE 0 END) AS expense_minor,
    SUM(CASE WHEN t.type = 'income' THEN t.amount_minor ELSE 0 END) -
    SUM(CASE WHEN t.type = 'expense' THEN t.amount_minor ELSE 0 END) AS net_minor,
    COUNT(*) FILTER (WHERE t.type IN ('income', 'expense')) AS transaction_count
FROM transactions t
WHERE t.type IN ('income', 'expense')
GROUP BY t.user_id, date_trunc('month', t.date);
```

### 6.2 Category Spending View
```sql
CREATE VIEW category_spending AS
SELECT 
    t.user_id,
    t.category_id,
    c.name AS category_name,
    c.color AS category_color,
    c.icon AS category_icon,
    date_trunc('month', t.date)::DATE AS month,
    SUM(t.amount_minor) AS total_minor,
    COUNT(*) AS transaction_count
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
WHERE t.type = 'expense' AND t.category_id IS NOT NULL
GROUP BY t.user_id, t.category_id, c.name, c.color, c.icon, date_trunc('month', t.date);
```

### 6.3 Budget Progress View
```sql
CREATE VIEW budget_progress AS
SELECT 
    b.id AS budget_id,
    b.user_id,
    b.category_id,
    b.name AS budget_name,
    b.amount_minor AS budget_amount_minor,
    b.currency,
    b.period,
    b.start_date,
    b.end_date,
    b.warning_thresholds,
    COALESCE(SUM(t.amount_minor), 0) AS spent_minor,
    b.amount_minor - COALESCE(SUM(t.amount_minor), 0) AS remaining_minor,
    CASE 
        WHEN b.amount_minor > 0 
        THEN ROUND((COALESCE(SUM(t.amount_minor), 0)::DECIMAL / b.amount_minor) * 100, 2)
        ELSE 0 
    END AS percentage_used
FROM budgets b
LEFT JOIN transactions t ON 
    t.user_id = b.user_id
    AND t.type = 'expense'
    AND (b.category_id IS NULL OR t.category_id = b.category_id)
    AND t.date >= b.start_date
    AND (b.end_date IS NULL OR t.date <= b.end_date)
GROUP BY b.id, b.user_id, b.category_id, b.name, b.amount_minor, b.currency, 
         b.period, b.start_date, b.end_date, b.warning_thresholds;
```

## 7. Seed Data

### 7.1 System Default Categories
```sql
-- Insert system categories (user_id = NULL)
INSERT INTO categories (user_id, name, icon, color, type, is_system, display_order) VALUES
-- Expense categories
(NULL, 'Food & Dining', 'utensils', '#EF4444', 'expense', TRUE, 1),
(NULL, 'Transportation', 'car', '#3B82F6', 'expense', TRUE, 2),
(NULL, 'Education', 'book-open', '#8B5CF6', 'expense', TRUE, 3),
(NULL, 'Shopping', 'shopping-bag', '#EC4899', 'expense', TRUE, 4),
(NULL, 'Entertainment', 'film', '#F59E0B', 'expense', TRUE, 5),
(NULL, 'Healthcare', 'heart-pulse', '#10B981', 'expense', TRUE, 6),
(NULL, 'Accommodation', 'home', '#6366F1', 'expense', TRUE, 7),
(NULL, 'Utilities', 'zap', '#14B8A6', 'expense', TRUE, 8),
(NULL, 'Travel', 'plane', '#F97316', 'expense', TRUE, 9),
(NULL, 'Others', 'more-horizontal', '#9CA3AF', 'expense', TRUE, 10),
-- Income categories
(NULL, 'Salary', 'briefcase', '#22C55E', 'income', TRUE, 100),
(NULL, 'Freelance', 'laptop', '#84CC16', 'income', TRUE, 101),
(NULL, 'Investments', 'trending-up', '#A3E635', 'income', TRUE, 102),
(NULL, 'Gifts', 'gift', '#BEF264', 'income', TRUE, 103),
(NULL, 'Refunds', 'rotate-ccw', '#D9F99D', 'income', TRUE, 104),
(NULL, 'Other Income', 'plus-circle', '#A3E635', 'income', TRUE, 105);
```

## 8. Migration Strategy

### 8.1 Migration Naming Convention
```
supabase/migrations/
├── 20240101000001_initial_schema.sql
├── 20240101000002_rls_policies.sql
├── 20240101000003_indexes.sql
├── 20240101000004_functions.sql
├── 20240101000005_views.sql
├── 20240101000006_seed_categories.sql
└── 20240101000007_triggers.sql
```

### 8.2 Migration Guidelines
- Each migration is idempotent where possible
- Use `IF NOT EXISTS` for tables, indexes, policies
- Test migrations on staging before production
- Rollback plan documented for each migration
- Migrations run automatically on backend deploy

## 9. RLS Testing Queries

### 9.1 Verify User Isolation
```sql
-- Test as user_1
SET ROLE authenticated;
SET request.jwt.claims = '{"sub": "user_1_uuid"}';

-- Should only see user_1's transactions
SELECT * FROM transactions;  -- Only user_1 data

-- Should fail to insert for user_2
INSERT INTO transactions (user_id, account_id, amount_minor, type, date) 
VALUES ('user_2_uuid', 'account_id', 1000, 'expense', CURRENT_DATE);
-- ERROR: policy violation
```

## 10. Performance Considerations

1. **Partitioning**: Consider partitioning `transactions` by month for large datasets
2. **Materialized Views**: For complex analytics, refresh periodically
3. **Connection Pooling**: Use Supabase PgBouncer (transaction mode)
4. **Query Optimization**: Use `EXPLAIN ANALYZE` for slow queries
5. **Archiving**: Move old transactions to archive table after 2 years

---

*This database design is the foundation for all application phases. Schema changes require new migrations and updates to this document.*
---

## Remediation-build database note

The local application now uses SQLAlchemy records in `backend/app/db.py` and a persistent SQLite development database by default. The current local ORM schema is deliberately documented separately from the original Supabase schema above. The original Supabase schema uses `auth.users`/`profiles` and different column names/types for accounts and transactions. A reviewed alignment migration and request-scoped RLS strategy are still required before connecting the current ORM backend to that existing Supabase PostgreSQL schema. Do not point `DATABASE_URL` at production Supabase until that alignment work is complete.
