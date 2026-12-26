-- Run this once in the Supabase SQL Editor.
create extension if not exists pgcrypto;

create table if not exists public.testimonials (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  role text not null,
  company text not null default '',
  linkedin text not null default '',
  testimonial text not null,
  date date not null default current_date,
  categories jsonb not null default '[]'::jsonb,
  validation jsonb not null default '{}'::jsonb,
  status text not null default 'pending'
    check (status in ('pending', 'approved', 'rejected')),
  created_at timestamptz not null default now(),
  approved_at timestamptz,
  rejected_at timestamptz
);

alter table public.testimonials enable row level security;

-- Intentionally create no anon/authenticated policies.
-- The backend uses the Supabase service-role key, stored only as a server secret.
