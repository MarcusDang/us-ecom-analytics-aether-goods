CREATE TABLE [raw].[raw_shopify_transactions] (
    [transaction_id] BIGINT          NULL,
    [order_id]       BIGINT          NULL,
    [parent_id]      BIGINT          NULL,
    [gateway]        VARCHAR (8000)  NULL,
    [kind]           VARCHAR (8000)  NULL,
    [status]         VARCHAR (8000)  NULL,
    [amount]         DECIMAL (12, 2) NULL,
    [fee]            DECIMAL (12, 2) NULL
);


GO