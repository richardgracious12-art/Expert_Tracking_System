-- SmartSpend AI Default Categories Seed Data
-- Phase 3: Authentication & Access Control
-- Seeds default system categories for common expense/income types

-- Default system categories for all users
-- These categories are created as system categories (user_id = NULL, is_system = TRUE)
-- They will appear in every user's category list as defaults

INSERT INTO categories (name, icon, color, type, is_system, display_order, created_at, updated_at)
VALUES
    ('Housing', '🏠', '#3B82F6', 'expense', TRUE, 1, NOW(), NOW()),
    ('Rent/Mortgage', '🏠', '#3B82F6', 'expense', TRUE, 1, NOW(), NOW()),
    ('Utilities', '⚡', '#F59E0B', 'expense', TRUE, 2, NOW(), NOW()),
    ('Electricity', '⚡', '#F59E0B', 'expense', TRUE, 2, NOW(), NOW()),
    ('Water', '💧', '#06B6D4', 'expense', TRUE, 2, NOW(), NOW()),
    ('Gas', '🔥', '#EF4444', 'expense', TRUE, 2, NOW(), NOW()),
    ('Internet', '🌐', '#8B5CF6', 'expense', TRUE, 2, NOW(), NOW()),

    ('Transportation', '🚗', '#10B981', 'expense', TRUE, 3, NOW(), NOW()),
    ('Car Payment', '🚗', '#10B981', 'expense', TRUE, 3, NOW(), NOW()),
    ('Gas/Fuel', '⛽', '#EF4444', 'expense', TRUE, 3, NOW(), NOW()),
    ('Public Transit', '🚌', '#64748B', 'expense', TRUE, 3, NOW(), NOW()),
    ('Ride Share', '🚕', '#8B5CF6', 'expense', TRUE, 3, NOW(), NOW()),
    ('Parking', '🅿️', '#F97316', 'expense', TRUE, 3, NOW(), NOW()),
    ('Maintenance', '🔧', '#9CA3AF', 'expense', TRUE, 3, NOW(), NOW()),

    ('Food', '🍽️', '#F97316', 'expense', TRUE, 4, NOW(), NOW()),
    ('Groceries', '🛒', '#F97316', 'expense', TRUE, 4, NOW(), NOW()),
    ('Restaurants', '🍴', '#F97316', 'expense', TRUE, 4, NOW(), NOW()),
    ('Food Delivery', '📦', '#F97316', 'expense', TRUE, 4, NOW(), NOW()),
    ('Coffee Shops', '☕', '#F59E0B', 'expense', TRUE, 4, NOW(), NOW()),

    ('Shopping', '🛍️', '#8B5CF6', 'expense', TRUE, 5, NOW(), NOW()),
    ('Clothing', '👗', '#8B5CF6', 'expense', TRUE, 5, NOW(), NOW()),
    ('Electronics', '📱', '#8B5CF6', 'expense', TRUE, 5, NOW(), NOW()),
    ('Home Goods', '🏡', '#8B5CF6', 'expense', TRUE, 5, NOW(), NOW()),

    ('Healthcare', '🏥', '#DC2626', 'expense', TRUE, 6, NOW(), NOW()),
    ('Insurance', '🛡️', '#DC2626', 'expense', TRUE, 6, NOW(), NOW()),
    ('Medications', '💊', '#DC2626', 'expense', TRUE, 6, NOW(), NOW()),
    ('Doctor Visits', '👨‍⚕️', '#DC2626', 'expense', TRUE, 6, NOW(), NOW()),

    ('Entertainment', '🎉', '#FBBF24', 'expense', TRUE, 7, NOW(), NOW()),
    ('Streaming', '📺', '#FBBF24', 'expense', TRUE, 7, NOW(), NOW()),
    ('Games', '🎮', '#FBBF24', 'expense', TRUE, 7, NOW(), NOW()),
    ('Travel', '✈️', '#FBBF24', 'expense', TRUE, 7, NOW(), NOW()),

    ('Personal', '💇', '#14B8A6', 'expense', TRUE, 8, NOW(), NOW()),
    ('Fitness', '🏋️', '#14B8A6', 'expense', TRUE, 8, NOW(), NOW()),
    ('Subscriptions', '📅', '#14B8A6', 'expense', TRUE, 8, NOW(), NOW()),
    ('Gifts', '🎁', '#14B8A6', 'expense', TRUE, 8, NOW(), NOW()),

    ('Income', '💰', '#10B981', 'income', TRUE, 9, NOW(), NOW()),
    ('Salary', '👔', '#10B981', 'income', TRUE, 9, NOW(), NOW()),
    ('Bonus', '🎁', '#10B981', 'income', TRUE, 9, NOW(), NOW()),
    ('Freelance', '💻', '#10B981', 'income', TRUE, 9, NOW(), NOW()),
    ('Investment', '📈', '#10B981', 'income', TRUE, 9, NOW(), NOW()),
    ('Interest/Dividends', '💰', '#10B981', 'income', TRUE, 9, NOW(), NOW()),
    ('Refunds', '↩️', '#10B981', 'income', TRUE, 9, NOW(), NOW()),
    ('Other Income', '💵', '#10B981', 'income', TRUE, 9, NOW(), NOW());

-- Set parent-child relationships for category hierarchy
-- Update Housing to be parent of Rent/Mortgage
UPDATE categories SET parent_id = (SELECT id FROM categories WHERE name = 'Housing' AND type = 'expense' LIMIT 1)
WHERE name = 'Rent/Mortgage' AND type = 'expense';

UPDATE categories SET parent_id = (SELECT id FROM categories WHERE name = 'Utilities' AND type = 'expense' LIMIT 1)
WHERE name IN ('Electricity', 'Water', 'Gas', 'Internet');

UPDATE categories SET parent_id = (SELECT id FROM categories WHERE name = 'Transportation' AND type = 'expense' LIMIT 1)
WHERE name IN ('Car Payment', 'Gas/Fuel', 'Public Transit', 'Ride Share', 'Parking', 'Maintenance');

UPDATE categories SET parent_id = (SELECT id FROM categories WHERE name = 'Food' AND type = 'expense' LIMIT 1)
WHERE name IN ('Groceries', 'Restaurants', 'Food Delivery', 'Coffee Shops');

UPDATE categories SET parent_id = (SELECT id FROM categories WHERE name = 'Shopping' AND type = 'expense' LIMIT 1)
WHERE name IN ('Clothing', 'Electronics', 'Home Goods');

UPDATE categories SET parent_id = (SELECT id FROM categories WHERE name = 'Healthcare' AND type = 'expense' LIMIT 1)
WHERE name IN ('Insurance', 'Medications', 'Doctor Visits');

UPDATE categories SET parent_id = (SELECT id FROM categories WHERE name = 'Entertainment' AND type = 'expense' LIMIT 1)
WHERE name IN ('Streaming', 'Games', 'Travel');

UPDATE categories SET parent_id = (SELECT id FROM categories WHERE name = 'Personal' AND type = 'expense' LIMIT 1)
WHERE name IN ('Subscriptions', 'Gifts');

-- Income categories don't have sub-categories (they're all top-level under Income)

-- Verification: Count seeded categories
DO $$
DECLARE
    expense_count INTEGER;
    income_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO expense_count FROM categories WHERE type = 'expense' AND is_system = TRUE;
    SELECT COUNT(*) INTO income_count FROM categories WHERE type = 'income' AND is_system = TRUE;

    RAISE NOTICE 'Seeded % system expense categories', expense_count;
    RAISE NOTICE 'Seeded % system income categories', income_count;
    RAISE NOTICE 'Total system categories: %', expense_count + income_count;
END $$;