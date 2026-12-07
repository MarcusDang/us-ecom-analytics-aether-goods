---- CREATING 3PL SHIPMENT VIEW
create   view silver.int_3pl_shipments_summary as
with clean_shipments as (
    select
        s.shipment_id,
        s.order_id,
        s.origin_warehouse_code,
        cast(s.billed_zone as int) as billed_zone,
        cast(s.actual_scale_weight_lbs as decimal(8,2)) as actual_weight_lbs,
        cast(s.dimensional_weight_lbs as decimal(8,2)) as dim_weight_lbs,
        cast(coalesce(s.base_freight_charge, 0) as decimal(10,4)) as base_freight_charge,
        cast(COALESCE(s.fuel_surcharge, 0) as decimal(10,4)) as fuel_surcharge,
        cast(coalesce(s.residential_surcharge, 0) as decimal(10,4)) as residential_surcharge,
        cast(coalesce(s.peak_surcharge, 0) as decimal(10,4)) as peak_surcharge,
        cast(coalesce(s.pick_pack_fee, 0) as decimal(10,4)) as pick_pack_fee,
        s.shipped_at
    from raw.raw_3pl_shipments as s
    inner join silver.stg_shopify_orders as o
        on s.order_id = o.order_id
    ),

distinct_wh as (
    select distinct order_id, origin_warehouse_code
    from clean_shipments
    ),

wh_list as (
    select
        order_id,
        string_agg(origin_warehouse_code, ', ') WITHIN group (order by origin_warehouse_code) as fulfillment_nodes_list
    from distinct_wh
    group by order_id
)
SELECT
    cs.order_id, 
    count(distinct cs.shipment_id) as total_box_count,
    count(distinct cs.origin_warehouse_code) as unique_warehouse_count,
    cast(case when count(distinct cs.shipment_id) > 1 then 1 else 0 end as bit) as is_split_shipment,
    cast(case when count(distinct cs.origin_warehouse_code) > 1 then 1 else 0 end as bit) as is_multi_origin_split,
    wl.fulfillment_nodes_list,
    max(cs.billed_zone) as max_billed_zone,
    sum(
        case when cs.actual_weight_lbs >= cs.dim_weight_lbs 
            then cs.actual_weight_lbs else cs.dim_weight_lbs end
        ) as total_billed_weight_lbs,
    sum(cs.base_freight_charge) as total_base_freight_amount,
    sum(cs.fuel_surcharge) as total_fuel_surcharge_amount,
    sum(cs.residential_surcharge) as total_residential_surcharge_amount,
    sum(cs.peak_surcharge) as total_peak_surcharge_amount,
    sum(cs.pick_pack_fee) as total_pick_pack_fee_amount,
    sum(
        cs.base_freight_charge + cs.fuel_surcharge + cs.residential_surcharge + cs.peak_surcharge + cs.pick_pack_fee) as total_outbound_shipping_cost_amount,
    min(cs.shipped_at) as first_shipped_at,
    max(cs.shipped_at) as max_shipped_at    
    
from clean_shipments as cs
inner join wh_list as wl on cs.order_id = wl.order_id
group by cs.order_id, wl.fulfillment_nodes_list;

GO