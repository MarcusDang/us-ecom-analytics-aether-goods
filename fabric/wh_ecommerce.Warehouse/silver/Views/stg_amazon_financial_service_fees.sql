-- 2. Phí vận hành cấp tài khoản FBA (Storage, Inbound Placement...)
CREATE   VIEW silver.stg_amazon_financial_service_fees AS
SELECT
    service_fee_id,
    CAST(settlement_id AS BIGINT)            AS settlement_id,
    fee_type,
    CAST(posted_date AS DATE)                AS posted_date,
    CAST(amount AS DECIMAL(14,4))            AS amount
FROM raw.raw_amazon_financial_service_fees;

GO