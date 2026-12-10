CREATE TABLE [gold].[fct_pnl_ledger] (
    [date_key]     DATE            NULL,
    [channel_key]  VARCHAR (20)    NULL,
    [pnl_tier]     VARCHAR (20)    NULL,
    [line_item]    VARCHAR (50)    NULL,
    [sort_order]   INT             NULL,
    [amount]       DECIMAL (14, 4) NULL,
    [source_table] VARCHAR (30)    NULL
);


GO