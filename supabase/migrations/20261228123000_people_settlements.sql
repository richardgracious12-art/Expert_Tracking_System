-- People & Settlements: private personal ledger for money involving other people.
CREATE TABLE IF NOT EXISTS public.people_money_items (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
 person_name text NOT NULL CHECK(char_length(btrim(person_name)) BETWEEN 1 AND 120), person_contact text CHECK(person_contact IS NULL OR char_length(person_contact)<=160),
 kind text NOT NULL CHECK(kind IN ('lent','borrowed','entrusted')), amount_minor bigint NOT NULL CHECK(amount_minor>0 AND amount_minor<=99999999999999),
 currency char(3) NOT NULL DEFAULT 'INR' CHECK(currency ~ '^[A-Z]{3}$'), transaction_date date NOT NULL DEFAULT CURRENT_DATE CHECK(transaction_date<=CURRENT_DATE),
 due_date date, purpose text NOT NULL DEFAULT '' CHECK(char_length(purpose)<=500), created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS public.people_money_payments (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), item_id uuid NOT NULL REFERENCES public.people_money_items(id) ON DELETE CASCADE,
 user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE, amount_minor bigint NOT NULL CHECK(amount_minor>0),
 payment_date date NOT NULL DEFAULT CURRENT_DATE CHECK(payment_date<=CURRENT_DATE), note text NOT NULL DEFAULT '' CHECK(char_length(note)<=300), created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.people_money_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.people_money_payments ENABLE ROW LEVEL SECURITY;
CREATE POLICY people_money_items_owner_all ON public.people_money_items FOR ALL USING(user_id=auth.uid()) WITH CHECK(user_id=auth.uid());
CREATE POLICY people_money_payments_owner_all ON public.people_money_payments FOR ALL USING(user_id=auth.uid() AND EXISTS(SELECT 1 FROM public.people_money_items i WHERE i.id=item_id AND i.user_id=auth.uid())) WITH CHECK(user_id=auth.uid() AND EXISTS(SELECT 1 FROM public.people_money_items i WHERE i.id=item_id AND i.user_id=auth.uid()));
CREATE INDEX IF NOT EXISTS idx_people_money_items_owner_date ON public.people_money_items(user_id,transaction_date DESC);
CREATE INDEX IF NOT EXISTS idx_people_money_payments_item ON public.people_money_payments(user_id,item_id,payment_date DESC);
CREATE OR REPLACE FUNCTION public.record_people_money_payment(p_item_id uuid,p_amount_minor bigint,p_payment_date date,p_note text DEFAULT '')
RETURNS jsonb LANGUAGE plpgsql SECURITY INVOKER SET search_path=public,pg_temp AS $$
DECLARE v_user_id uuid:=auth.uid(); v_item public.people_money_items%ROWTYPE; v_paid bigint;
BEGIN
 IF v_user_id IS NULL THEN RAISE EXCEPTION 'Authentication required' USING ERRCODE='42501'; END IF;
 IF p_amount_minor IS NULL OR p_amount_minor<=0 THEN RAISE EXCEPTION 'Payment amount must be positive' USING ERRCODE='22003'; END IF;
 IF p_payment_date IS NULL OR p_payment_date>CURRENT_DATE THEN RAISE EXCEPTION 'Invalid payment date' USING ERRCODE='22023'; END IF;
 SELECT * INTO v_item FROM public.people_money_items WHERE id=p_item_id AND user_id=v_user_id FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Settlement not found' USING ERRCODE='P0002'; END IF;
 SELECT COALESCE(SUM(amount_minor),0) INTO v_paid FROM public.people_money_payments WHERE item_id=p_item_id AND user_id=v_user_id;
 IF v_paid+p_amount_minor>v_item.amount_minor THEN RAISE EXCEPTION 'Payment exceeds the outstanding amount' USING ERRCODE='22003'; END IF;
 INSERT INTO public.people_money_payments(item_id,user_id,amount_minor,payment_date,note) VALUES(p_item_id,v_user_id,p_amount_minor,p_payment_date,COALESCE(p_note,''));
 RETURN jsonb_build_object('item_id',p_item_id,'paid_minor',v_paid+p_amount_minor,'remaining_minor',v_item.amount_minor-v_paid-p_amount_minor);
END; $$;
REVOKE ALL ON FUNCTION public.record_people_money_payment(uuid,bigint,date,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.record_people_money_payment(uuid,bigint,date,text) TO authenticated;
