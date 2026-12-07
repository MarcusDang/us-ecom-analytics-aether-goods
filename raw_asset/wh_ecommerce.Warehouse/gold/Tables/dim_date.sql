CREATE TABLE [gold].[dim_date] (
    [date_key]         DATE         NULL,
    [year_num]         INT          NULL,
    [quarter_num]      INT          NULL,
    [month_num]        INT          NULL,
    [year_month]       VARCHAR (7)  NULL,
    [month_name]       VARCHAR (15) NULL,
    [month_start_date] DATE         NULL,
    [iso_week_num]     INT          NULL,
    [is_q3_2026]       BIT          NULL
);


GO