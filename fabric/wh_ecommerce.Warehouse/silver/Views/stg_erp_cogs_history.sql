-- 2. Staging ERP COGS History
create   view silver.stg_erp_cogs_history as
select
    sku,
    cast(effective_start_date as date) as effective_start_date,
    cast(effective_end_date as date) as effective_end_date,
    cast(is_current as BIT) as id_current,
    cast(unit_mfg_cost as decimal(10,4)) as unit_mfg_cost,
    cast(unit_ocean_freight as decimal(10,4)) as unit_ocean_freight,
    cast(unit_customs_tariff as decimal(10,4)) as unit_customs_tariff, 
    cast(landed_unit_cost as decimal(10,4)) as unit_landed_cogs
from raw.raw_erp_product_landed_cogs_history;

GO