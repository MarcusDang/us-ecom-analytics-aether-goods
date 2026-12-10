CREATE TABLE [raw].[raw_shopify_order_line_refunds] (
    [order_line_refund_id] BIGINT          NULL,
    [refund_id]            BIGINT          NULL,
    [order_line_id]        BIGINT          NULL,
    [quantity]             INT             NULL,
    [subtotal]             DECIMAL (12, 2) NULL,
    [restock_type]         VARCHAR (8000)  NULL
);


GO