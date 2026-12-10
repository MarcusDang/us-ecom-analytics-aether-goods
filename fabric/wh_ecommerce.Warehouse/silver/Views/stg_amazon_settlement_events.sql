-- 1. Sổ cái sự kiện đơn hàng FBA (dương = tiền vào, âm = phí/hoàn tiền)
create   view silver.stg_amazon_settlement_events as 
SELECT
    event_id,
    CAST(settlement_id AS BIGINT)            AS settlement_id,
    amazon_order_id,
    posted_date_time,
    CAST(posted_date_time AS DATE)           AS posted_date,
    transaction_type,                        -- Order, Refund, ServiceFeeEvent
    amount_type,                             -- ItemPrice, ItemFees, Promotion
    amount_description,                      -- Principal, Commission, FBAWeightBasedFee...
    sku,
    CAST(COALESCE(quantity, 0) AS INT)       AS quantity,
    CAST(amount AS DECIMAL(14,4))            AS amount
FROM raw.raw_amazon_settlement_events;

GO