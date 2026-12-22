-- Starter model: point this at a DuckDB table/view loaded from Silver Parquet.
select
    event_id,
    cast(event_ts as timestamp) as event_ts,
    user_id,
    session_id,
    event_type,
    product_id,
    cast(quantity as integer) as quantity,
    cast(unit_price as double) as unit_price,
    customer_id,
    category_id,
    order_id,
    stock_after,
    source
from read_parquet('../data/silver/events.parquet')
