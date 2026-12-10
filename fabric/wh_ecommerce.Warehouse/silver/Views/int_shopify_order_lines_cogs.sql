create   view silver.int_shopify_order_lines_cogs as 
with line_agg as (
    SELECT
        order_id,
        sum(gross_line_amount) as total_order_gross_amount,
        sum(direct_line_discount_amount) as total_direct_line_discounts
    from silver.stg_shopify_order_lines
    group by order_id
),

allocated_prep as (
    select
        ol.order_line_id,
        ol.order_id,
        o.created_at as order_created_at,   
        cast(o.created_at as date) as order_date,
        ol.sku,
        ol.quantity, 
        ol.unit_price,
        ol.gross_line_amount,
        ol.direct_line_discount_amount,
        -- is it the check gate? unallocated_header_discount
        CASE
            when o.total_discounts - la.total_direct_line_discounts > 0
            then o.total_discounts - la.total_direct_line_discounts
            else cast(0.00 as decimal(14,4)) 
        END as unallocated_header_discount,

        --- why I need this line_gross_weight? 
        CASE
            when la.total_order_gross_amount = 0 then cast(0.0 as decimal(18,8))
            else cast(ol.gross_line_amount as decimal(18,8)) / la.total_order_gross_amount 
        END as line_gross_weight,

        row_number() over (
            partition by ol.order_id
            order by ol.gross_line_amount desc, ol.order_line_id asc) as rank_by_value
    
    from silver.stg_shopify_order_lines as ol
    inner join silver.stg_shopify_orders as o on ol.order_id = o.order_id -- get target order_id only
    inner join line_agg as la on ol.order_id = la.order_id
),

allocated_calc as (
    select
        *,
        cast(round(unallocated_header_discount * line_gross_weight, 2) as decimal(14,4)) as raw_prorated_discount
    from allocated_prep
    )

, residual as (
    select
        order_id, 
        unallocated_header_discount - sum(raw_prorated_discount) as rounding_residual
    from allocated_calc
    group by order_id, unallocated_header_discount
)

, lines_discounted as (
    select
        ac.order_line_id,
        ac.order_id,
        ac.order_created_at, 
        ac.order_date,
        ac.sku,
        ac.quantity,
        ac.unit_price,
        ac.gross_line_amount,
        ac.direct_line_discount_amount,
        case
            when ac.rank_by_value = 1 then ac.raw_prorated_discount + r.rounding_residual
            else ac.raw_prorated_discount
        end as prorated_header_discount_amount
    from allocated_calc as ac
    inner join residual as r on ac.order_id = r.order_id)
--- ĐANG STOP Ở CHỖ ALLOCATED_CALC  

select
    ld.order_line_id,
    ld.order_id,
    ld.order_created_at,
    ld.order_date,
    ld.sku,
    ld.quantity,
    ld.unit_price,
    ld.gross_line_amount,
    ld.direct_line_discount_amount,
    ld.prorated_header_discount_amount,
    (ld.gross_line_amount - ld.direct_line_discount_amount - ld.prorated_header_discount_amount) as net_product_sales_amount,
    c.effective_start_date as cogs_effective_from, 
    c.unit_mfg_cost,
    c.unit_ocean_freight,
    c.unit_customs_tariff, 
    c.unit_landed_cogs,
    (ld.quantity * c.unit_mfg_cost) as total_mfg_cost_amount, 
    (ld.quantity * c.unit_ocean_freight) as total_ocean_freight_amount,
    (ld.quantity * c.unit_customs_tariff) as total_customs_tariff_amount,
    (ld.quantity * c.unit_landed_cogs) as total_landed_cogs_amount
from lines_discounted as ld
left join silver.stg_erp_cogs_history as c
    on ld.sku = c.sku
    and ld.order_date between c.effective_start_date and c.effective_end_date;

GO