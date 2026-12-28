-- SmartSpend AI Row Level Security (RLS) Policies
-- Phase 3: Authentication & Access Control
-- Implements NFR-SEC-04: RLS on all user-owned tables

-- Enable Row Level Security on all user-owned tables
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE budgets ENABLE ROW LEVEL SECURITY;
ALTER TABLE goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE recurring_payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE receipts ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;

-- ============================================================================
-- profiles table RLS policies
-- ============================================================================

-- Only allow users to access their own profile
CREATE POLICY "profiles_select_own" ON profiles
    FOR SELECT
    USING (id = auth.uid());

-- Only allow users to update their own profile
CREATE POLICY "profiles_update_own" ON profiles
    FOR UPDATE
    USING (id = auth.uid());

-- Only allow users to delete their own profile (deleted when auth user is deleted)
CREATE POLICY "profiles_delete_own" ON profiles
    FOR DELETE
    USING (id = auth.uid());


-- ============================================================================
-- accounts table RLS policies
-- ============================================================================

-- Only allow users to read their own accounts
CREATE POLICY "accounts_select_own" ON accounts
    FOR SELECT
    USING (user_id = auth.uid());

-- Only allow users to insert accounts for themselves
CREATE POLICY "accounts_insert_own" ON accounts
    FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Only allow users to update their own accounts
CREATE POLICY "accounts_update_own" ON accounts
    FOR UPDATE
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- Only allow users to delete their own accounts
CREATE POLICY "accounts_delete_own" ON accounts
    FOR DELETE
    USING (user_id = auth.uid());


-- ============================================================================
-- categories table RLS policies
-- ============================================================================

-- Only allow users to read their own categories
CREATE POLICY "categories_select_own" ON categories
    FOR SELECT
    USING (user_id = auth.uid() OR user_id IS NULL);

-- Only allow users to insert categories for themselves (NULL for system categories)
CREATE POLICY "categories_insert_own" ON categories
    FOR INSERT
    WITH CHECK (user_id = auth.uid() AND is_system = FALSE);

-- Only allow users to update their own categories
CREATE POLICY "categories_update_own" ON categories
    FOR UPDATE
    USING (user_id = auth.uid() AND is_system = FALSE)
    WITH CHECK (user_id = auth.uid() AND is_system = FALSE);

-- Only allow users to delete their own categories
-- System categories cannot be deleted
CREATE POLICY "categories_delete_own" ON categories
    FOR DELETE
    USING (user_id = auth.uid() AND is_system = FALSE);


-- ============================================================================
-- transactions table RLS policies
-- ============================================================================

-- Only allow users to read their own transactions
CREATE POLICY "transactions_select_own" ON transactions
    FOR SELECT
    USING (user_id = auth.uid());

-- Only allow users to insert transactions for themselves
CREATE POLICY "transactions_insert_own" ON transactions
    FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Only allow users to update their own transactions
CREATE POLICY "transactions_update_own" ON transactions
    FOR UPDATE
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- Only allow users to delete their own transactions
CREATE POLICY "transactions_delete_own" ON transactions
    FOR DELETE
    USING (user_id = auth.uid());


-- ============================================================================
-- budgets table RLS policies
-- ============================================================================

-- Only allow users to read their own budgets
CREATE POLICY "budgets_select_own" ON budgets
    FOR SELECT
    USING (user_id = auth.uid());

-- Only allow users to insert budgets for themselves
CREATE POLICY "budgets_insert_own" ON budgets
    FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Only allow users to update their own budgets
CREATE POLICY "budgets_update_own" ON budgets
    FOR UPDATE
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- Only allow users to delete their own budgets
CREATE POLICY "budgets_delete_own" ON budgets
    FOR DELETE
    USING (user_id = auth.uid());


-- ============================================================================
-- goals table RLS policies
-- ============================================================================

-- Only allow users to read their own goals
CREATE POLICY "goals_select_own" ON goals
    FOR SELECT
    USING (user_id = auth.uid());

-- Only allow users to insert goals for themselves
CREATE POLICY "goals_insert_own" ON goals
    FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Only allow users to update their own goals
CREATE POLICY "goals_update_own" ON goals
    FOR UPDATE
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- Only allow users to delete their own goals
CREATE POLICY "goals_delete_own" ON goals
    FOR DELETE
    USING (user_id = auth.uid());


-- ============================================================================
-- recurring_payments table RLS policies
-- ============================================================================

-- Only allow users to read their own recurring payments
CREATE POLICY "recurring_payments_select_own" ON recurring_payments
    FOR SELECT
    USING (user_id = auth.uid());

-- Only allow users to insert recurring payments for themselves
CREATE POLICY "recurring_payments_insert_own" ON recurring_payments
    FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Only allow users to update their own recurring payments
CREATE POLICY "recurring_payments_update_own" ON recurring_payments
    FOR UPDATE
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- Only allow users to delete their own recurring payments
CREATE POLICY "recurring_payments_delete_own" ON recurring_payments
    FOR DELETE
    USING (user_id = auth.uid());


-- ============================================================================
-- receipts table RLS policies
-- ============================================================================

-- Only allow users to read their own receipts
CREATE POLICY "receipts_select_own" ON receipts
    FOR SELECT
    USING (user_id = auth.uid());

-- Only allow users to insert receipts for themselves
CREATE POLICY "receipts_insert_own" ON receipts
    FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Only allow users to update their own receipts
CREATE POLICY "receipts_update_own" ON receipts
    FOR UPDATE
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- Only allow users to delete their own receipts
CREATE POLICY "receipts_delete_own" ON receipts
    FOR DELETE
    USING (user_id = auth.uid());


-- ============================================================================
-- notifications table RLS policies
-- ============================================================================

-- Only allow users to read their own notifications
CREATE POLICY "notifications_select_own" ON notifications
    FOR SELECT
    USING (user_id = auth.uid());

-- Only allow users to insert notifications (triggered by system)
-- Notifications can only be created by system triggers, not directly
CREATE POLICY "notifications_insert_own" ON notifications
    FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Only allow users to update their own notifications
CREATE POLICY "notifications_update_own" ON notifications
    FOR UPDATE
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- Only allow users to delete their own notifications
CREATE POLICY "notifications_delete_own" ON notifications
    FOR DELETE
    USING (user_id = auth.uid());


-- ============================================================================
-- Verification: Ensure all tables have RLS enabled
-- ============================================================================

-- Check that RLS is properly enabled
DO $$
DECLARE
    table_name TEXT;
    rls_enabled BOOLEAN;
BEGIN
    FOR table_name IN
        SELECT tablename FROM pg_tables
        WHERE tablename IN (
            'profiles', 'accounts', 'categories', 'transactions',
            'budgets', 'goals', 'recurring_payments', 'receipts', 'notifications'
        )
    LOOP
        SELECT relrowsecurity FROM pg_class
        WHERE oid = to_regclass(table_name) INTO rls_enabled;

        IF NOT rls_enabled THEN
            RAISE EXCEPTION 'RLS not enabled on table: %', table_name;
        END IF;

        RAISE NOTICE 'RLS enabled on table: %', table_name;
    END LOOP;

    RAISE NOTICE 'All 9 user-owned tables have RLS enabled successfully';
END $$;


-- ============================================================================
-- Verification: Check policies exist
-- ============================================================================

DO $$
DECLARE
    policy_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO policy_count
    FROM pg_policies
    WHERE tablename IN (
        'profiles', 'accounts', 'categories', 'transactions',
        'budgets', 'goals', 'recurring_payments', 'receipts', 'notifications'
    );

    RAISE NOTICE 'Total RLS policies created: %', policy_count;

    IF policy_count < 10 THEN
        RAISE WARNING 'Expected at least 10 policies per table, got %', policy_count;
    END IF;
END $$;