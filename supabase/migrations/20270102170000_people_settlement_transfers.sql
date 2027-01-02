-- Add one-way person-to-person transfers to the private People & Settlements ledger.
-- A transfer is a completed movement of money, not a loan or an amount owed.
ALTER TABLE public.people_money_items
  DROP CONSTRAINT IF EXISTS people_money_items_kind_check;
ALTER TABLE public.people_money_items
  ADD CONSTRAINT people_money_items_kind_check
  CHECK (kind IN ('lent', 'borrowed', 'entrusted', 'transfer'));
