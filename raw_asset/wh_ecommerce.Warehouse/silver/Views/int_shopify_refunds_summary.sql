create   view silver.int_shopify_refunds_summary as 
select
    r.order_id,
    count(distinct r.refund_id) as total_refund_events_count,
    max(cast(r.refund_date as date)) as first_refund_date,
    min(cast(r.refund_date as date)) as last_refund_date,
    sum(cast(olr.quantity as int)) as total_units_returned_count,
    sum(cast(olr.subtotal as decimal(14,4))) as gross_returned_sales_amount,

    sum(
        case
            when lower(olr.restock_type) = 'no_restock'
            then cast(olr.quantity as int) * c.unit_landed_cogs
            else cast(0.00 as decimal(14,4))
        end
    ) as damaged_scrap_writeoff_amount,
    
    sum(
        case
            when lower(olr.restock_type) = 'return'
            then cast(4.50 as decimal(14,4))
            else cast(0.00 as decimal(14,4))
        end 
    ) as restocked_inspection_fee_amount --- cost to return fixed as $4.5

from raw.raw_shopify_refunds as r
inner join silver.stg_shopify_orders as o -- o:order
    on r.order_id = o.order_id
inner join raw.raw_shopify_order_line_refunds as olr -- olr:order-line-refund
    on r.refund_id = olr.refund_id
inner join silver.int_shopify_order_lines_cogs as c
    on olr.order_line_id = c.order_line_id
group by r.order_id
;

GO