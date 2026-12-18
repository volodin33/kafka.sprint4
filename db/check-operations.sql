BEGIN;

-- Each sample is inserted in a single transaction, so its users share created_at.
SELECT id AS john_id, created_at AS sample_time
FROM public.users
WHERE name = 'John Doe' AND email IN ('john@example.com', 'john.updated@example.com')
ORDER BY id DESC LIMIT 1
\gset

\if :{?only_delete}
\else
UPDATE public.users SET email = 'john.updated@example.com'
WHERE id = :john_id AND email = 'john@example.com'
RETURNING id AS updated_user
\gset

CREATE TABLE IF NOT EXISTS public.filter_check (
    id BIGSERIAL PRIMARY KEY,
    marker TEXT NOT NULL
);

INSERT INTO public.filter_check (marker)
VALUES ('spf4-filter-' || clock_timestamp())
RETURNING marker;

UPDATE public.orders SET quantity = 3
WHERE user_id = :john_id AND product_name = 'Product A'
RETURNING id AS updated_order
\gset
\echo UPDATE users.id=:updated_user orders.id=:updated_order
\endif

\if :{?only_update}
\else
SELECT id AS bob_id FROM public.users
WHERE name = 'Bob Brown' AND email = 'bob@example.com' AND created_at = :'sample_time'
\gset

DELETE FROM public.orders WHERE user_id = :bob_id AND product_name = 'Product E'
RETURNING id AS deleted_order
\gset

DELETE FROM public.users WHERE id = :bob_id
RETURNING id AS deleted_user
\gset
\echo DELETE orders.id=:deleted_order users.id=:deleted_user
\endif

COMMIT;
