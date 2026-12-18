BEGIN;

WITH new_users AS (
    INSERT INTO public.users (name, email)
    VALUES
        ('John Doe', 'john@example.com'),
        ('Jane Smith', 'jane@example.com'),
        ('Alice Johnson', 'alice@example.com'),
        ('Bob Brown', 'bob@example.com')
    RETURNING id, email
), new_orders AS (
    INSERT INTO public.orders (user_id, product_name, quantity)
    SELECT id, 'Product A', 2 FROM new_users WHERE email = 'john@example.com'
    UNION ALL
    SELECT id, 'Product B', 1 FROM new_users WHERE email = 'john@example.com'
    UNION ALL
    SELECT id, 'Product C', 5 FROM new_users WHERE email = 'jane@example.com'
    UNION ALL
    SELECT id, 'Product D', 3 FROM new_users WHERE email = 'alice@example.com'
    UNION ALL
    SELECT id, 'Product E', 4 FROM new_users WHERE email = 'bob@example.com'
    RETURNING id, user_id, product_name, quantity
)
SELECT id, user_id, product_name, quantity
FROM new_orders
ORDER BY id;

COMMIT;
