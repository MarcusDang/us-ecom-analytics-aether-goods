CREATE TABLE [raw].[raw_amazon_settlement_events] (
    [event_id]           VARCHAR (8000)  NULL,
    [settlement_id]      BIGINT          NULL,
    [amazon_order_id]    VARCHAR (8000)  NULL,
    [posted_date_time]   DATETIME2 (6)   NULL,
    [transaction_type]   VARCHAR (8000)  NULL,
    [amount_type]        VARCHAR (8000)  NULL,
    [amount_description] VARCHAR (8000)  NULL,
    [sku]                VARCHAR (8000)  NULL,
    [quantity]           INT             NULL,
    [amount]             DECIMAL (12, 2) NULL
);


GO