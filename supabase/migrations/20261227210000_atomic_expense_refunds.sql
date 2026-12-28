-- Atomic refund creation with row locking and ownership checks.
CREATE OR REPLACE FUNCTION public.create_expense_refund(
    p_original_transaction_id UUID,
    p_account_id UUID,
    p_amount_minor BIGINT,
    p_currency CHAR(3),
    p_transaction_date DATE,
    p_description TEXT DEFAULT '',
    p_merchant TEXT DEFAULT NULL,
    p_payment_method TEXT DEFAULT NULL,
    p_category_id UUID DEFAULT NULL
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_user_id UUID := auth.uid();
    v_original public.transactions%ROWTYPE;
    v_refunded BIGINT;
    v_refund public.transactions%ROWTYPE;
BEGIN
    IF v_user_id IS NULL THEN
        RAISE EXCEPTION 'Authentication required' USING ERRCODE = '42501';
    END IF;
    IF p_amount_minor IS NULL OR p_amount_minor <= 0 OR p_amount_minor > 99999999999999 THEN
        RAISE EXCEPTION 'Refund amount is outside the permitted range' USING ERRCODE = '22003';
    END IF;
    IF p_transaction_date IS NULL OR p_transaction_date > CURRENT_DATE OR p_currency IS NULL THEN
        RAISE EXCEPTION 'Invalid refund currency or date' USING ERRCODE = '22023';
    END IF;

    SELECT * INTO v_original
      FROM public.transactions
     WHERE id = p_original_transaction_id
       AND user_id = v_user_id
       AND type = 'expense'
     FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Original expense not found' USING ERRCODE = 'P0002';
    END IF;
    IF p_account_id IS DISTINCT FROM v_original.account_id
       OR p_currency IS DISTINCT FROM v_original.currency THEN
        RAISE EXCEPTION 'Refund must use the original expense account and currency' USING ERRCODE = '22023';
    END IF;
    IF p_category_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM public.categories
         WHERE id = p_category_id
           AND (user_id = v_user_id OR user_id IS NULL)
    ) THEN
        RAISE EXCEPTION 'Category is not available to this user' USING ERRCODE = '22023';
    END IF;

    SELECT COALESCE(SUM(amount_minor), 0)::BIGINT INTO v_refunded
      FROM public.transactions
     WHERE user_id = v_user_id
       AND type = 'refund'
       AND refund_original_id = v_original.id;

    IF v_refunded + p_amount_minor > v_original.amount_minor THEN
        RAISE EXCEPTION 'Refund exceeds remaining refundable amount' USING ERRCODE = '23514';
    END IF;

    INSERT INTO public.transactions (
        user_id, account_id, category_id, amount_minor, currency, type, date,
        description, merchant, payment_method, refund_original_id
    ) VALUES (
        v_user_id, v_original.account_id,
        COALESCE(p_category_id, v_original.category_id),
        p_amount_minor, v_original.currency, 'refund', p_transaction_date,
        LEFT(COALESCE(p_description, ''), 500), p_merchant, p_payment_method,
        v_original.id
    ) RETURNING * INTO v_refund;

    RETURN to_jsonb(v_refund);
END;
$$;

REVOKE ALL ON FUNCTION public.create_expense_refund(UUID, UUID, BIGINT, CHAR, DATE, TEXT, TEXT, TEXT, UUID) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.create_expense_refund(UUID, UUID, BIGINT, CHAR, DATE, TEXT, TEXT, TEXT, UUID) TO authenticated;