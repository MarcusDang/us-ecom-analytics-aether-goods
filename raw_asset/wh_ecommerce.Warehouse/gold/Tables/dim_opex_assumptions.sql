CREATE TABLE [gold].[dim_opex_assumptions] (
    [date_key]        DATE            NULL,
    [channel_key]     VARCHAR (20)    NULL,
    [pnl_tier]        VARCHAR (20)    NULL,
    [line_item]       VARCHAR (50)    NULL,
    [sort_order]      INT             NULL,
    [amount]          DECIMAL (14, 2) NULL,
    [assumption_note] VARCHAR (150)   NULL
);


GO