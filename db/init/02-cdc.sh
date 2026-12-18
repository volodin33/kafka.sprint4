#!/bin/sh
set -eu

: "${CDC_PASSWORD:?Set CDC_PASSWORD in docker-compose.yaml}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=cdc_password="$CDC_PASSWORD" <<'SQL'
SELECT format('CREATE ROLE spf4_cdc WITH LOGIN REPLICATION PASSWORD %L', :'cdc_password')
WHERE NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'spf4_cdc') \gexec
ALTER ROLE spf4_cdc WITH LOGIN REPLICATION PASSWORD :'cdc_password';
GRANT CONNECT ON DATABASE spf4 TO spf4_cdc;
GRANT USAGE ON SCHEMA public TO spf4_cdc;
GRANT SELECT ON public.users, public.orders TO spf4_cdc;

SELECT 'CREATE PUBLICATION spf4_pub'
WHERE NOT EXISTS (SELECT FROM pg_catalog.pg_publication WHERE pubname = 'spf4_pub') \gexec
SELECT 'ALTER PUBLICATION spf4_pub ADD TABLE public.users'
WHERE NOT EXISTS (SELECT FROM pg_catalog.pg_publication_tables WHERE pubname = 'spf4_pub' AND schemaname = 'public' AND tablename = 'users') \gexec
SELECT 'ALTER PUBLICATION spf4_pub ADD TABLE public.orders'
WHERE NOT EXISTS (SELECT FROM pg_catalog.pg_publication_tables WHERE pubname = 'spf4_pub' AND schemaname = 'public' AND tablename = 'orders') \gexec
SQL
