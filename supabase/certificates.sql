-- Run once in the SQL editor of a dedicated institution-approved project.
begin;
create schema if not exists certificate_private;
revoke all on schema certificate_private from public, anon, authenticated;
create table certificate_private.admins (
  user_id uuid primary key references auth.users(id) on delete cascade
);
alter table certificate_private.admins enable row level security;
create table public.cd_certificates (
  code uuid primary key default gen_random_uuid(),
  number text not null unique default ('CD-' || to_char(current_date,'YYYY') || '-' || upper(replace(gen_random_uuid()::text,'-',''))),
  recipient text not null check (char_length(btrim(recipient)) between 1 and 160),
  kind text not null check (kind in ('diploma','certificate')),
  issuer text not null check (char_length(btrim(issuer)) between 1 and 160),
  purpose text not null check (char_length(btrim(purpose)) between 1 and 300),
  achievement text not null default '' check (char_length(achievement)<=160),
  issued_on date not null,
  revoked boolean not null default false,
  created_at timestamptz not null default now(),
  check (char_length(btrim(number)) between 1 and 80)
);
alter table public.cd_certificates enable row level security;
revoke all on public.cd_certificates from public, anon, authenticated;
grant select on public.cd_certificates to authenticated;
grant insert (number, recipient, kind, issuer, purpose, achievement, issued_on) on public.cd_certificates to authenticated;
grant update (revoked) on public.cd_certificates to authenticated;
create function public.cd_is_admin() returns boolean
language sql stable security definer set search_path = ''
as $$ select exists(select 1 from certificate_private.admins where user_id = auth.uid()) $$;
revoke all on function public.cd_is_admin() from public, anon, authenticated;
grant execute on function public.cd_is_admin() to authenticated;
create policy cd_read on public.cd_certificates for select to authenticated using ((select public.cd_is_admin()));
create policy cd_create on public.cd_certificates for insert to authenticated with check ((select public.cd_is_admin()));
create policy cd_revoke on public.cd_certificates for update to authenticated using ((select public.cd_is_admin())) with check ((select public.cd_is_admin()));
-- Public lookup only via exact high-entropy code; no search or list endpoint.
-- Revoked records reveal only their status, not the recipient.
create function public.cd_verify(p_code uuid) returns jsonb
language sql stable security definer set search_path = ''
as $$
  select coalesce((select case when revoked then jsonb_build_object('status','revoked')
  else jsonb_build_object('status','valid','number',number,'recipient',recipient,
    'kind',kind,'issuer',issuer,'purpose',purpose,'achievement',achievement,'issued_on',issued_on)
  end from public.cd_certificates where code=p_code),jsonb_build_object('status','not_found'))
$$;
revoke all on function public.cd_verify(uuid) from public, anon, authenticated;
grant execute on function public.cd_verify(uuid) to anon, authenticated;
commit;
-- After creating the user in Auth > Users, run separately with the actual UUID:
-- insert into certificate_private.admins(user_id) values ('00000000-0000-0000-0000-000000000000');

