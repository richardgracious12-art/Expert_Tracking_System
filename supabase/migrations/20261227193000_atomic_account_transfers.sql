-- Atomic, RLS-respecting account transfer.
CREATE OR REPLACE FUNCTION public.create_account_transfer(
    p_source_account_id UUID,
    p_destination_account_id UUID,
    p_amount_minor BIGINT,
    p_currency CHAR(3),
    p_transaction_date DATE,
    p_description TEXT DEFAULT '',
    p_merchant TEXT DEFAULT NULL,
    p_payment_method TEXT DEFAULT NULL
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_user_id UUID := auth.uid();
    v_source public.accounts%ROWTYPE;
    v_destination public.accounts%ROWTYPE;
    v_source_tx public.transactions%ROWTYPE;
    v_destination_tx public.transactions%ROWTYPE;
    v_source_tx_id UUID := gen_random_uuid();
    v_destination_tx_id UUID := gen_random_uuid();
    v_note TEXT := NULLIF(BTRIM(COALESCE(p_description, '')), '');
BEGIN
    IF v_user_id IS NULL THEN
        RAISE EXCEPTION 'Authentication required' USING ERRCODE = '42501';
    END IF;
    IF p_amount_minor IS NULL OR p_amount_minor <= 0 OR p_amount_minor > 99999999999999 THEN
        RAISE EXCEPTION 'Transfer amount is outside the permitted range' USING ERRCODE = '22003';
    END IF;
    IF p_source_account_id IS NULL OR p_destination_account_id IS NULL
       OR p_source_account_id = p_destination_account_id THEN
        RAISE EXCEPTION 'Transfer requires two different accounts' USING ERRCODE = '22023';
    END IF;
    IF p_currency IS NULL OR p_transaction_date IS NULL OR p_transaction_date > CURRENT_DATE THEN
        RAISE EXCEPTION 'Invalid transfer currency or date' USING ERRCODE = '22023';
    END IF;

    PERFORM id FROM public.accounts
     WHERE id IN (p_source_account_id, p_destination_account_id)
       AND user_id = v_user_id AND is_archived = FALSE
     ORDER BY id FOR UPDATE;

    SELECT * INTO v_source FROM public.accounts
     WHERE id = p_source_account_id AND user_id = v_user_id AND is_archived = FALSE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Source account not found' USING ERRCODE = 'P0002'; END IF;

    SELECT * INTO v_destination FROM public.accounts
     WHERE id = p_destination_account_id AND user_id = v_user_id AND is_archived = FALSE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Destination account not found' USING ERRCODE = 'P0002'; END IF;

    IF v_source.currency <> v_destination.currency OR v_source.currency <> p_currency THEN
        RAISE EXCEPTION 'Transfer account currencies must match' USING ERRCODE = '22023';
    END IF;

    -- The self-referencing FK is immediate: insert source first without its
    -- reciprocal ID, then destination pointing to source, then link source.
    INSERT INTO public.transactions (
        id, user_id, account_id, amount_minor, currency, type, date, description,
        merchant, payment_method
    ) VALUES (
        v_source_tx_id, v_user_id, v_source.id, p_amount_minor, p_currency, 'transfer', p_transaction_date,
        'Transfer to ' || v_destination.name || CASE WHEN v_note IS NULL THEN '' ELSE ': ' || v_note END,
        p_merchant, p_payment_method
    ) RETURNING * INTO v_source_tx;

    INSERT INTO public.transactions (
        id, user_id, account_id, amount_minor, currency, type, date, description,
        merchant, payment_method, transfer_pair_id
    ) VALUES (
        v_destination_tx_id, v_user_id, v_destination.id, p_amount_minor, p_currency, 'transfer', p_transaction_date,
        'Transfer from ' || v_source.name || CASE WHEN v_note IS NULL THEN '' ELSE ': ' || v_note END,
        p_merchant, p_payment_method, v_source_tx_id
    ) RETURNING * INTO v_destination_tx;

    UPDATE public.transactions
       SET transfer_pair_id = v_destination_tx_id
     WHERE id = v_source_tx_id AND user_id = v_user_id
     RETURNING * INTO v_source_tx;

    RETURN jsonb_build_object('source', to_jsonb(v_source_tx), 'destination', to_jsonb(v_destination_tx));
END;
$$;

REVOKE ALL ON FUNCTION public.create_account_transfer(UUID, UUID, BIGINT, CHAR, DATE, TEXT, TEXT, TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.create_account_transfer(UUID, UUID, BIGINT, CHAR, DATE, TEXT, TEXT, TEXT) TO authenticated;