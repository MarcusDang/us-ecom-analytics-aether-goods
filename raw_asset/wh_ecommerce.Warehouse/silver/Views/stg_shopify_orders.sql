/* Create Silver and Gold schema
create schema silver; 
go
create schema gold;
go
*/ 

create   view silver.stg_shopify_orders AS
with ranked_orders as (
    select
        t1.*,
        row_number() over (
            PARTITION by t1.order_id 
            order by t1.updated_at desc
            ) as rn

    from raw.raw_shopify_orders as t1
    where coalesce(t1.test, 0) = 0
        and not exists (
            select 1
            from raw.raw_shopify_transactions as t2
            where t2.order_id = t1.order_id
                and lower(t2.gateway) = 'bogus'
    )
    )
select 
    order_id,
    customer_id,
    created_at,
    updated_at,
    financial_status,
    subtotal_price,
    total_discounts,
    total_tax,
    total_shipping,
    total_price,
    shipping_address_state,
    shipping_address_zip
from ranked_orders
where rn = 1;

GO