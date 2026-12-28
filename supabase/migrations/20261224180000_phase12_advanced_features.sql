-- Phase 12: shared expense groups, memberships and expenses.
-- Apply manually to the development Supabase project after reviewing this migration.
CREATE TABLE IF NOT EXISTS public.shared_expense_groups (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 100),
  currency char(3) NOT NULL DEFAULT 'INR' CHECK (currency ~ '^[A-Z]{3}$'),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS public.shared_expense_members (
  group_id uuid NOT NULL REFERENCES public.shared_expense_groups(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  role text NOT NULL DEFAULT 'member' CHECK (role IN ('member','viewer')),
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(group_id,user_id)
);
CREATE TABLE IF NOT EXISTS public.shared_expenses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  group_id uuid NOT NULL REFERENCES public.shared_expense_groups(id) ON DELETE CASCADE,
  created_by uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  description text NOT NULL CHECK (char_length(description) BETWEEN 1 AND 200),
  amount_minor bigint NOT NULL CHECK (amount_minor > 0),
  currency char(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
  paid_by uuid NOT NULL REFERENCES public.profiles(id) ON DELETE RESTRICT,
  splits jsonb NOT NULL CHECK (jsonb_typeof(splits)='array' AND jsonb_array_length(splits)>0),
  created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.shared_expense_groups ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shared_expense_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shared_expenses ENABLE ROW LEVEL SECURITY;
CREATE POLICY shared_groups_owner_read ON public.shared_expense_groups FOR SELECT USING (owner_id=auth.uid() OR EXISTS (SELECT 1 FROM public.shared_expense_members m WHERE m.group_id=id AND m.user_id=auth.uid()));
CREATE POLICY shared_groups_owner_insert ON public.shared_expense_groups FOR INSERT WITH CHECK (owner_id=auth.uid());
CREATE POLICY shared_groups_owner_update ON public.shared_expense_groups FOR UPDATE USING (owner_id=auth.uid()) WITH CHECK (owner_id=auth.uid());
CREATE POLICY shared_groups_owner_delete ON public.shared_expense_groups FOR DELETE USING (owner_id=auth.uid());
CREATE POLICY shared_members_group_read ON public.shared_expense_members FOR SELECT USING (user_id=auth.uid() OR EXISTS (SELECT 1 FROM public.shared_expense_groups g WHERE g.id=group_id AND g.owner_id=auth.uid()));
CREATE POLICY shared_members_owner_manage ON public.shared_expense_members FOR ALL USING (EXISTS (SELECT 1 FROM public.shared_expense_groups g WHERE g.id=group_id AND g.owner_id=auth.uid())) WITH CHECK (EXISTS (SELECT 1 FROM public.shared_expense_groups g WHERE g.id=group_id AND g.owner_id=auth.uid()));
CREATE POLICY shared_expenses_group_read ON public.shared_expenses FOR SELECT USING (EXISTS (SELECT 1 FROM public.shared_expense_groups g WHERE g.id=group_id AND (g.owner_id=auth.uid() OR EXISTS (SELECT 1 FROM public.shared_expense_members m WHERE m.group_id=g.id AND m.user_id=auth.uid()))));
CREATE POLICY shared_expenses_member_insert ON public.shared_expenses FOR INSERT WITH CHECK (created_by=auth.uid() AND EXISTS (SELECT 1 FROM public.shared_expense_groups g WHERE g.id=group_id AND (g.owner_id=auth.uid() OR EXISTS (SELECT 1 FROM public.shared_expense_members m WHERE m.group_id=g.id AND m.user_id=auth.uid() AND m.role='member'))));
CREATE POLICY shared_expenses_creator_delete ON public.shared_expenses FOR DELETE USING (created_by=auth.uid());
CREATE INDEX IF NOT EXISTS idx_shared_expense_members_user ON public.shared_expense_members(user_id,group_id);
CREATE INDEX IF NOT EXISTS idx_shared_expenses_group_date ON public.shared_expenses(group_id,created_at DESC);

CREATE TABLE IF NOT EXISTS public.push_device_tokens (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  expo_push_token text NOT NULL CHECK (char_length(expo_push_token) BETWEEN 10 AND 512),
  platform text NOT NULL CHECK (platform IN ('ios','android')),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(user_id,expo_push_token)
);
ALTER TABLE public.push_device_tokens ENABLE ROW LEVEL SECURITY;
CREATE POLICY push_tokens_owner_all ON public.push_device_tokens FOR ALL USING (user_id=auth.uid()) WITH CHECK (user_id=auth.uid());
