-- Canonical, cross-device profile avatar and complete push-delivery removal.
ALTER TABLE public.profiles
  ADD COLUMN IF NOT EXISTS avatar_url text;

-- Seed the new canonical column from existing Supabase Auth metadata once.
UPDATE public.profiles AS profile
SET avatar_url = COALESCE(
  NULLIF(users.raw_user_meta_data->>'avatar_url', ''),
  NULLIF(users.raw_user_meta_data->>'picture', '')
)
FROM auth.users AS users
WHERE profile.id = users.id
  AND profile.avatar_url IS NULL
  AND (
    users.raw_user_meta_data->>'avatar_url' LIKE 'https://%'
    OR users.raw_user_meta_data->>'picture' LIKE 'https://%'
  );

-- New Google sign-ins also copy the provider image into the profile row.
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS trigger AS $$
BEGIN
  INSERT INTO public.profiles (id, full_name, avatar_url)
  VALUES (
    NEW.id,
    COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name'),
    COALESCE(
      NULLIF(NEW.raw_user_meta_data->>'avatar_url', ''),
      NULLIF(NEW.raw_user_meta_data->>'picture', '')
    )
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

ALTER TABLE public.profiles
  ALTER COLUMN notification_settings
  SET DEFAULT '{
    "budget_warnings": true,
    "recurring_reminders": true,
    "goal_milestones": true,
    "anomaly_alerts": true,
    "email_enabled": false
  }'::jsonb;

UPDATE public.profiles
SET notification_settings = COALESCE(notification_settings, '{}'::jsonb) - 'push_enabled';

DROP TABLE IF EXISTS public.web_push_subscriptions;
DROP TABLE IF EXISTS public.push_device_tokens;
