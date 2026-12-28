-- SmartSpend AI Phase 3 query indexes. Safe to re-run.
CREATE INDEX IF NOT EXISTS idx_profiles_id ON profiles(id);
CREATE INDEX IF NOT EXISTS idx_accounts_user_id_status ON accounts(user_id, is_archived);
CREATE INDEX IF NOT EXISTS idx_categories_user_type_parent ON categories(user_id, type, parent_id);
CREATE INDEX IF NOT EXISTS idx_transactions_user_date_type ON transactions(user_id, date DESC, type);
CREATE INDEX IF NOT EXISTS idx_transactions_user_account_type ON transactions(user_id, account_id, type);
CREATE INDEX IF NOT EXISTS idx_budgets_user_period_category ON budgets(user_id, period, category_id);
CREATE INDEX IF NOT EXISTS idx_goals_user_target ON goals(user_id, target_date);
CREATE INDEX IF NOT EXISTS idx_recurring_payments_user_status ON recurring_payments(user_id, status);
CREATE INDEX IF NOT EXISTS idx_receipts_user_status ON receipts(user_id, status);
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON notifications(user_id, read_at) WHERE read_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_transactions_transfer_pair ON transactions(transfer_pair_id) WHERE transfer_pair_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_transactions_refund_original ON transactions(refund_original_id) WHERE refund_original_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_transactions_ml_suggested ON transactions(ml_category_suggested) WHERE ml_category_suggested IS NOT NULL;
ANALYZE profiles;
ANALYZE accounts;
ANALYZE categories;
ANALYZE transactions;
