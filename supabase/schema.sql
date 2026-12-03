create table if not exists public.app_state (
    id smallint primary key check (id = 1),
    version bigint not null check (version >= 1),
    data jsonb not null
);

alter table public.app_state enable row level security;
revoke all on table public.app_state from anon, authenticated;
grant all on table public.app_state to service_role;
