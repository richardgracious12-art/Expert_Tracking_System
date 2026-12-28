-- Align RPC execute permissions with authenticated application access.
REVOKE ALL ON FUNCTION public.create_account_transfer(UUID, UUID, BIGINT, CHAR, DATE, TEXT, TEXT, TEXT) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.create_account_transfer(UUID, UUID, BIGINT, CHAR, DATE, TEXT, TEXT, TEXT) TO authenticated, service_role;
REVOKE ALL ON FUNCTION public.create_expense_refund(UUID, UUID, BIGINT, CHAR, DATE, TEXT, TEXT, TEXT, UUID) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.create_expense_refund(UUID, UUID, BIGINT, CHAR, DATE, TEXT, TEXT, TEXT, UUID) TO authenticated, service_role;

-- Evaluate auth.uid() once per statement rather than once per row.
DROP POLICY IF EXISTS people_money_items_owner_all ON public.people_money_items;
CREATE POLICY people_money_items_owner_all ON public.people_money_items
FOR ALL USING (user_id = (SELECT auth.uid()))
WITH CHECK (user_id = (SELECT auth.uid()));

DROP POLICY IF EXISTS people_money_payments_owner_all ON public.people_money_payments;
CREATE POLICY people_money_payments_owner_all ON public.people_money_payments
FOR ALL USING (
  user_id = (SELECT auth.uid())
  AND EXISTS (
    SELECT 1 FROM public.people_money_items i
    WHERE i.id = people_money_payments.item_id
      AND i.user_id = (SELECT auth.uid())
  )
)
WITH CHECK (
  user_id = (SELECT auth.uid())
  AND EXISTS (
    SELECT 1 FROM public.people_money_items i
    WHERE i.id = people_money_payments.item_id
      AND i.user_id = (SELECT auth.uid())
  )
);

DROP POLICY IF EXISTS "Users can delete own categorization feedback" ON public.transaction_category_feedback;
CREATE POLICY "Users can delete own categorization feedback"
ON public.transaction_category_feedback FOR DELETE
USING ((SELECT auth.uid()) = user_id);
DROP POLICY IF EXISTS "Users can insert own categorization feedback" ON public.transaction_category_feedback;
CREATE POLICY "Users can insert own categorization feedback"
ON public.transaction_category_feedback FOR INSERT
WITH CHECK ((SELECT auth.uid()) = user_id);
DROP POLICY IF EXISTS "Users can read own categorization feedback" ON public.transaction_category_feedback;
CREATE POLICY "Users can read own categorization feedback"
ON public.transaction_category_feedback FOR SELECT
USING ((SELECT auth.uid()) = user_id);

CREATE INDEX IF NOT EXISTS idx_people_money_payments_item_id ON public.people_money_payments(item_id);
CREATE INDEX IF NOT EXISTS idx_transaction_category_feedback_corrected_category_id ON public.transaction_category_feedback(corrected_category_id);
CREATE INDEX IF NOT EXISTS idx_transaction_category_feedback_predicted_category_id ON public.transaction_category_feedback(predicted_category_id);
