-- SmartSpend AI Database Schema
-- Phase 3: Authentication & Access Control
-- Initial schema with 9 user-owned tables

-- Helper function for updated_at trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 1. profiles (Extended User Profile)
CREATE TABLE IF NOT EXISTS profiles (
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
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Trigger to update updated_at
CREATE TRIGGER update_profiles_updated_at
    BEFORE UPDATE ON profiles
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Automatically create an application profile for each newly registered Supabase user.
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, full_name)
    VALUES (NEW.id, COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name'))
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();


-- 2. accounts (Financial Accounts)
CREATE TABLE IF NOT EXISTS accounts (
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


-- 3. categories (Transaction Categories)
CREATE TABLE IF NOT EXISTS categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES profiles(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    name TEXT NOT NULL CHECK (char_length(name) BETWEEN 1 AND 50),
    icon TEXT,
    color TEXT CHECK (color ~ '^#[0-9A-Fa-f]{6}$'),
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


-- 4. transactions (Core Financial Transactions)
CREATE TABLE IF NOT EXISTS transactions (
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
    receipt_id UUID,
    transfer_pair_id UUID REFERENCES transactions(id) ON DELETE SET NULL,
    refund_original_id UUID REFERENCES transactions(id) ON DELETE SET NULL,
    ml_category_suggested UUID REFERENCES categories(id) ON DELETE SET NULL,
    ml_confidence DECIMAL(3,2) CHECK (ml_confidence >= 0 AND ml_confidence <= 1),
    user_corrected BOOLEAN NOT NULL DEFAULT FALSE,
    is_recurring BOOLEAN NOT NULL DEFAULT FALSE,
    recurring_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER update_transactions_updated_at
    BEFORE UPDATE ON transactions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


-- 5. budgets (Budget Management)
CREATE TABLE IF NOT EXISTS budgets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    category_id UUID REFERENCES categories(id) ON DELETE CASCADE,
    name TEXT CHECK (char_length(name) <= 100),
    amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
    currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    period TEXT NOT NULL CHECK (period IN ('daily', 'weekly', 'monthly', 'quarterly', 'yearly', 'custom')),
    start_date DATE NOT NULL,
    end_date DATE,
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


-- 6. goals (Savings Goals)
CREATE TABLE IF NOT EXISTS goals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    title TEXT NOT NULL CHECK (char_length(title) BETWEEN 1 AND 100),
    target_amount_minor BIGINT NOT NULL CHECK (target_amount_minor > 0),
    current_amount_minor BIGINT NOT NULL DEFAULT 0 CHECK (current_amount_minor >= 0),
    currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    target_date DATE,
    account_id UUID REFERENCES accounts(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT current_not_exceed_target CHECK (current_amount_minor <= target_amount_minor)
);

CREATE TRIGGER update_goals_updated_at
    BEFORE UPDATE ON goals
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


-- 7. recurring_payments (Recurring Payment Detection & Management)
CREATE TABLE IF NOT EXISTS recurring_payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    merchant TEXT NOT NULL CHECK (char_length(merchant) BETWEEN 1 AND 200),
    amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
    currency CHAR(3) NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    category_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    account_id UUID REFERENCES accounts(id) ON DELETE SET NULL,
    frequency TEXT NOT NULL CHECK (frequency IN ('daily', 'weekly', 'monthly', 'quarterly', 'yearly')),
    day_of_month INT CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_week INT CHECK (day_of_week BETWEEN 0 AND 6),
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


-- 8. receipts (OCR Receipt Processing)
CREATE TABLE IF NOT EXISTS receipts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    file_size INT NOT NULL CHECK (file_size > 0 AND file_size <= 10485760),
    mime_type TEXT NOT NULL CHECK (mime_type IN ('image/jpeg', 'image/png', 'image/webp', 'application/pdf')),
    ocr_engine TEXT CHECK (ocr_engine IN ('easyocr', 'paddleocr', 'tesseract')),
    ocr_raw_text TEXT,
    extracted_merchant TEXT,
    extracted_date DATE,
    extracted_total_minor BIGINT CHECK (extracted_total_minor > 0),
    extracted_tax_minor BIGINT CHECK (extracted_tax_minor >= 0),
    extracted_items JSONB,
    confidence_scores JSONB,
    status TEXT NOT NULL DEFAULT 'processing' CHECK (status IN ('processing', 'completed', 'failed', 'confirmed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER update_receipts_updated_at
    BEFORE UPDATE ON receipts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


-- 9. notifications (In-App Notifications)
CREATE TABLE IF NOT EXISTS notifications (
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
    data JSONB,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Note: No trigger needed for notifications (read_at is set separately)

-- Cross-table references are added after all referenced tables exist.
ALTER TABLE transactions
    ADD CONSTRAINT transactions_receipt_fk FOREIGN KEY (receipt_id) REFERENCES receipts(id) ON DELETE SET NULL;
ALTER TABLE transactions
    ADD CONSTRAINT transactions_recurring_fk FOREIGN KEY (recurring_id) REFERENCES recurring_payments(id) ON DELETE SET NULL;

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_accounts_user_id ON accounts(user_id);
CREATE INDEX IF NOT EXISTS idx_accounts_user_archived ON accounts(user_id, is_archived);
CREATE INDEX IF NOT EXISTS idx_accounts_display_order ON accounts(user_id, display_order);

CREATE INDEX IF NOT EXISTS idx_categories_user_id ON categories(user_id);
CREATE INDEX IF NOT EXISTS idx_categories_parent_id ON categories(parent_id);
CREATE INDEX IF NOT EXISTS idx_categories_type ON categories(type);
CREATE INDEX IF NOT EXISTS idx_categories_system ON categories(is_system) WHERE is_system = TRUE;

CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions(user_id, date DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_user_category ON transactions(user_id, category_id);
CREATE INDEX IF NOT EXISTS idx_transactions_user_account ON transactions(user_id, account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_user_type ON transactions(user_id, type);
CREATE INDEX IF NOT EXISTS idx_transactions_user_merchant ON transactions(user_id, merchant) WHERE merchant IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_transactions_recurring ON transactions(recurring_id) WHERE recurring_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_transactions_ml_suggested ON transactions(ml_category_suggested) WHERE ml_category_suggested IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_budgets_user_id ON budgets(user_id);
CREATE INDEX IF NOT EXISTS idx_budgets_user_period ON budgets(user_id, period, start_date);
CREATE INDEX IF NOT EXISTS idx_budgets_user_category ON budgets(user_id, category_id);

CREATE INDEX IF NOT EXISTS idx_goals_user_id ON goals(user_id);
CREATE INDEX IF NOT EXISTS idx_goals_user_target_date ON goals(user_id, target_date);

CREATE INDEX IF NOT EXISTS idx_recurring_user_status ON recurring_payments(user_id, status);
CREATE INDEX IF NOT EXISTS idx_recurring_next_expected ON recurring_payments(next_expected_date) WHERE status = 'active';

CREATE INDEX IF NOT EXISTS idx_receipts_user_id ON receipts(user_id);
CREATE INDEX IF NOT EXISTS idx_receipts_status ON receipts(user_id, status);

CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON notifications(user_id, read_at);
CREATE INDEX IF NOT EXISTS idx_notifications_user_created ON notifications(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_unread ON notifications(user_id, created_at DESC) WHERE read_at IS NULL;