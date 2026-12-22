select
    cast(event_ts as date) as event_date,
    count(*) as total_events,
    count(distinct session_id) as sessions,
    count(distinct customer_id) as unique_customers,
    sum(case when event_type = 'product_view' then 1 else 0 end) as product_views,
    sum(case when event_type = 'add_to_cart' then 1 else 0 end) as add_to_cart_events,
    sum(case when event_type = 'purchase' then 1 else 0 end) as purchases
from {{ ref('stg_events') }}
group by 1
