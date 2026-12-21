-- Run only after certificates.sql in SQL editor. Rolls back all synthetic data.
begin;
insert into public.cd_certificates(code,number,recipient,kind,issuer,purpose,issued_on)
values ('00000000-0000-4000-8000-000000000001','__SECURITY_TEST__','Synthetic Test','diploma','Test','Test',current_date);
set local role anon;
do $$ begin
  if has_table_privilege(current_user,'public.cd_certificates','SELECT') or has_table_privilege(current_user,'public.cd_certificates','INSERT') then
    raise exception 'anon table access';
  end if;
  if public.cd_verify('00000000-0000-4000-8000-000000000001')->>'status' <> 'valid' then raise exception 'valid lookup failed'; end if;
  if public.cd_verify('00000000-0000-4000-8000-000000000002')->>'status' <> 'not_found' then raise exception 'unknown lookup failed'; end if;
end $$;
reset role;
update public.cd_certificates set revoked=true where number='__SECURITY_TEST__';
set local role anon;
do $$ begin
  if public.cd_verify('00000000-0000-4000-8000-000000000001') <> '{"status":"revoked"}'::jsonb then raise exception 'revoked lookup leaks data'; end if;
end $$;
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000000003',true);
do $$ begin
  if public.cd_is_admin() then raise exception 'unexpected admin'; end if;
  if exists(select 1 from public.cd_certificates) then raise exception 'non-admin rows visible'; end if;
  begin
    insert into public.cd_certificates(number,recipient,kind,issuer,purpose,issued_on) values ('__DENIED__','Test','diploma','Test','Test',current_date);
    raise exception 'non-admin insert succeeded';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;
rollback;

