create   view silver.int_shopify_transactions_summary as 
with valid_tx as (
    select
        t1.order_id,
        lower(t1.gateway) as gateway,
        cast(t1.amount as decimal(14,4)) as amount,
        cast(t1.fee as decimal(14,4)) as fee
    from raw.raw_shopify_transactions as t1
    inner join silver.stg_shopify_orders as t2
        on t1.order_id = t2.order_id
    where lower(t1.kind) in ('sale', 'capture')
        and lower(t1.status) = 'success'
        and lower(t1.gateway) <> 'bogus'
)
select * from valid_tx;

GO