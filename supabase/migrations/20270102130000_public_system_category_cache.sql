-- Public anonymous reads are limited to global, system-owned category metadata.
-- User-created categories remain available only through authenticated RLS policies.
DROP POLICY IF EXISTS categories_public_system_select ON public.categories;
CREATE POLICY categories_public_system_select
ON public.categories
FOR SELECT
TO anon
USING (user_id IS NULL AND is_system = TRUE);
