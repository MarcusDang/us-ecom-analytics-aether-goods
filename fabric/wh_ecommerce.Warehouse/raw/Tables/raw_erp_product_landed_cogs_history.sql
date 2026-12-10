CREATE TABLE [raw].[raw_erp_product_landed_cogs_history] (
    [cogs_id]              BIGINT          NULL,
    [sku]                  VARCHAR (8000)  NULL,
    [unit_mfg_cost]        DECIMAL (12, 2) NULL,
    [unit_ocean_freight]   DECIMAL (12, 2) NULL,
    [unit_customs_tariff]  DECIMAL (12, 2) NULL,
    [landed_unit_cost]     DECIMAL (12, 2) NULL,
    [effective_start_date] DATE            NULL,
    [effective_end_date]   DATE            NULL,
    [is_current]           BIT             NULL
);


GO