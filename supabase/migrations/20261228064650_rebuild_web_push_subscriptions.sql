-- Rebuild browser push subscriptions with explicit Data API grants and owner-only RLS.
DROP TABLE IF EXISTS public.web_push_subscriptions;

CREATE TABLE public.web_push_subscriptions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    endpoint text NOT NULL UNIQUE,
    subscription jsonb NOT NULL CHECK (jsonb_typeof(subscription) = 'object'),
    user_agent text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.web_push_subscriptions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.web_push_subscriptions FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.web_push_subscriptions TO authenticated;

CREATE POLICY web_push_subscriptions_owner_all
ON public.web_push_subscriptions
FOR ALL
TO authenticated
USING ((SELECT auth.uid()) = user_id)
WITH CHECK ((SELECT auth.uid()) = user_id);

CREATE INDEX web_push_subscriptions_user_id_idx
ON public.web_push_subscriptions(user_id);
