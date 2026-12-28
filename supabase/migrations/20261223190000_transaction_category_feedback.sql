-- Phase 8: private user feedback used as labelled examples for future AI predictions.
create table if not exists public.transaction_category_feedback (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    description text not null check (char_length(description) between 1 and 500),
    merchant text check (merchant is null or char_length(merchant) <= 200),
    transaction_type text not null check (transaction_type in ('income', 'expense')),
    predicted_category_id uuid null references public.categories(id) on delete set null,
    corrected_category_id uuid not null references public.categories(id) on delete cascade,
    amount_minor bigint null check (amount_minor is null or amount_minor > 0),
    created_at timestamptz not null default now()
);

create index if not exists idx_transaction_category_feedback_user_created
    on public.transaction_category_feedback (user_id, created_at desc);

alter table public.transaction_category_feedback enable row level security;

drop policy if exists "Users can read own categorization feedback" on public.transaction_category_feedback;
create policy "Users can read own categorization feedback"
    on public.transaction_category_feedback for select
    using (auth.uid() = user_id);

drop policy if exists "Users can insert own categorization feedback" on public.transaction_category_feedback;
create policy "Users can insert own categorization feedback"
    on public.transaction_category_feedback for insert
    with check (auth.uid() = user_id);

drop policy if exists "Users can delete own categorization feedback" on public.transaction_category_feedback;
create policy "Users can delete own categorization feedback"
    on public.transaction_category_feedback for delete
    using (auth.uid() = user_id);
