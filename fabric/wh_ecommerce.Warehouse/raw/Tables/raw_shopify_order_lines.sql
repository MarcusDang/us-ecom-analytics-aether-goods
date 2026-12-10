CREATE TABLE [raw].[raw_shopify_order_lines] (
    [order_line_id]  BIGINT          NULL,
    [order_id]       BIGINT          NULL,
    [product_id]     BIGINT          NULL,
    [variant_id]     BIGINT          NULL,
    [sku]            VARCHAR (8000)  NULL,
    [quantity]       BIGINT          NULL,
    [price]          DECIMAL (38, 6) NULL,
    [total_discount] DECIMAL (38, 6) NULL,
    [properties]     VARCHAR (8000)  NULL
);


GO