CREATE TABLE [raw].[raw_amazon_financial_service_fees] (
    [service_fee_id] VARCHAR (8000)  NULL,
    [settlement_id]  BIGINT          NULL,
    [fee_type]       VARCHAR (8000)  NULL,
    [posted_date]    DATE            NULL,
    [amount]         DECIMAL (12, 2) NULL
);


GO