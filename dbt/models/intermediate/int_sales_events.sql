select
    event_id,
    event_ts,
    cast(event_ts as date) as event_date,
    customer_id,
    session_id,
    product_id,
    category_id,
    order_id,
    quantity,
    unit_price,
    quantity * unit_price as sales_amount
from {{ ref('stg_events') }}
where event_type = 'purchase'
