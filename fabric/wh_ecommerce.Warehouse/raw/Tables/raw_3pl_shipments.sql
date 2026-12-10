CREATE TABLE [raw].[raw_3pl_shipments] (
    [shipment_id]             VARCHAR (8000)  NULL,
    [order_id]                BIGINT          NULL,
    [origin_warehouse_code]   VARCHAR (8000)  NULL,
    [destination_postal_code] VARCHAR (8000)  NULL,
    [carrier_service_tier]    VARCHAR (8000)  NULL,
    [actual_scale_weight_lbs] DECIMAL (10, 2) NULL,
    [package_length_in]       DECIMAL (10, 2) NULL,
    [package_width_in]        DECIMAL (10, 2) NULL,
    [package_height_in]       DECIMAL (10, 2) NULL,
    [dimensional_weight_lbs]  DECIMAL (10, 2) NULL,
    [billed_zone]             INT             NULL,
    [base_freight_charge]     DECIMAL (12, 2) NULL,
    [fuel_surcharge]          DECIMAL (12, 2) NULL,
    [residential_surcharge]   DECIMAL (12, 2) NULL,
    [peak_surcharge]          DECIMAL (12, 2) NULL,
    [pick_pack_fee]           DECIMAL (12, 2) NULL,
    [shipped_at]              DATETIME2 (6)   NULL
);


GO