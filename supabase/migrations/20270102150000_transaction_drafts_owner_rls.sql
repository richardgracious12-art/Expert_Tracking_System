-- Private saved transaction drafts. API filters and RLS both enforce ownership.
CREATE TABLE IF NOT EXISTS public.transaction_drafts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    title text NOT NULL DEFAULT 'Untitled draft' CHECK (char_length(btrim(title)) BETWEEN 1 AND 160),
    draft_type text NOT NULL DEFAULT 'expense' CHECK (draft_type IN ('expense', 'income', 'transfer')),
    data jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(data) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.transaction_drafts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.transaction_drafts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS transaction_drafts_owner_select ON public.transaction_drafts;
DROP POLICY IF EXISTS transaction_drafts_owner_insert ON public.transaction_drafts;
DROP POLICY IF EXISTS transaction_drafts_owner_update ON public.transaction_drafts;
DROP POLICY IF EXISTS transaction_drafts_owner_delete ON public.transaction_drafts;
CREATE POLICY transaction_drafts_owner_select ON public.transaction_drafts FOR SELECT TO authenticated USING (user_id = auth.uid());
CREATE POLICY transaction_drafts_owner_insert ON public.transaction_drafts FOR INSERT TO authenticated WITH CHECK (user_id = auth.uid());
CREATE POLICY transaction_drafts_owner_update ON public.transaction_drafts FOR UPDATE TO authenticated USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());
CREATE POLICY transaction_drafts_owner_delete ON public.transaction_drafts FOR DELETE TO authenticated USING (user_id = auth.uid());
GRANT SELECT, INSERT, UPDATE, DELETE ON public.transaction_drafts TO authenticated;
CREATE INDEX IF NOT EXISTS idx_transaction_drafts_owner_updated ON public.transaction_drafts (user_id, updated_at DESC, id);
