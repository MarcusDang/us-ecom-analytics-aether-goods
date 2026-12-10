-- 1. Staging Order Lines (filter oput rows of 85 testing order)
create   view silver.stg_shopify_order_lines as
select
    cast(ol.order_line_id as bigint) as order_line_id,
    cast(ol.order_id as BIGINT) as order_id, 
    ol.sku, 
    cast(ol.quantity as int) as quantity,
    cast(ol.price as decimal(14,4)) as unit_price,
    cast(ol.quantity * ol.price as decimal(14,4)) as gross_line_amount,
    cast(COALESCE(ol.total_discount, 0) as decimal(14,4)) as direct_line_discount_amount

from raw.raw_shopify_order_lines as ol 
inner join silver.stg_shopify_orders as o
    on ol.order_id = o.order_id;

GO