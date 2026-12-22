select
    product_id,
    count(*) filter (where event_type = 'product_view') as product_views,
    count(*) filter (where event_type = 'add_to_cart') as add_to_cart_events,
    count(*) filter (where event_type = 'purchase') as purchases,
    coalesce(sum(sales_amount), 0) as sales_amount
from (
    select
        event_id,
        event_type,
        product_id,
        0.0 as sales_amount
    from {{ ref('stg_events') }}
    union all
    select
        event_id,
        'purchase' as event_type,
        product_id,
        sales_amount
    from {{ ref('int_sales_events') }}
) activity
group by 1
