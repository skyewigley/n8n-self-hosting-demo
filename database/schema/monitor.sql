create table if not exists products (
    id bigint generated always as identity primary key,
    url text not null unique,
    name text,
    created_at timestamptz not null default now()
);

create table if not exists price_checks (
    id bigint generated always as identity primary key,
    product_id bigint not null references products (id) on delete cascade,
    price numeric(10, 2),
    in_stock boolean,
    checked_at timestamptz not null default now()
);

create index if not exists price_checks_product_id_checked_at_idx
    on price_checks (product_id, checked_at desc);
