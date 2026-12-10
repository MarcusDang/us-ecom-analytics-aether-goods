CREATE TABLE [raw].[raw_shopify_orders] (
    [order_id]               BIGINT          NULL,
    [customer_id]            BIGINT          NULL,
    [created_at]             DATETIME2 (6)   NULL,
    [updated_at]             DATETIME2 (6)   NULL,
    [financial_status]       VARCHAR (8000)  NULL,
    [subtotal_price]         DECIMAL (12, 2) NULL,
    [total_discounts]        DECIMAL (12, 2) NULL,
    [total_tax]              DECIMAL (12, 2) NULL,
    [total_shipping]         DECIMAL (12, 2) NULL,
    [total_price]            DECIMAL (12, 2) NULL,
    [shipping_address_state] VARCHAR (8000)  NULL,
    [shipping_address_zip]   VARCHAR (8000)  NULL,
    [test]                   BIT             NULL
);


GO