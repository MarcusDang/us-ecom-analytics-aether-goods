CREATE   PROCEDURE gold.usp_refresh_pnl_mart
    @run_qa BIT = 1
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        -- =========================================================
        -- 1. DIM_DATE (2026-07-01 -> 2026-10-31)
        -- =========================================================
        DROP TABLE IF EXISTS gold.dim_date;

        CREATE TABLE gold.dim_date AS
        WITH n AS (
            SELECT v FROM (VALUES (0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) AS t(v)
        ),
        nums AS (
            SELECT (a.v * 100) + (b.v * 10) + c.v AS seq
            FROM n a CROSS JOIN n b CROSS JOIN n c
        ),
        dates AS (
            SELECT DATEADD(DAY, seq, CAST('2026-07-01' AS DATE)) AS date_key
            FROM nums
            WHERE DATEADD(DAY, seq, CAST('2026-07-01' AS DATE)) <= CAST('2026-10-31' AS DATE)
        )
        SELECT
            date_key,
            YEAR(date_key)                                            AS year_num,
            DATEPART(QUARTER, date_key)                               AS quarter_num,
            MONTH(date_key)                                           AS month_num,
            CONVERT(VARCHAR(7), date_key, 120)                        AS year_month,
            CAST(DATENAME(MONTH, date_key) AS VARCHAR(15))            AS month_name,
            DATEFROMPARTS(YEAR(date_key), MONTH(date_key), 1)         AS month_start_date,
            DATEPART(ISO_WEEK, date_key)                              AS iso_week_num,
            CASE WHEN date_key BETWEEN '2026-07-01' AND '2026-09-30'
                 THEN CAST(1 AS BIT) ELSE CAST(0 AS BIT) END          AS is_q3_2026
        FROM dates;

        -- =========================================================
        -- 2. DIM_CHANNEL
        -- =========================================================
        DROP TABLE IF EXISTS gold.dim_channel;

        CREATE TABLE gold.dim_channel AS
        SELECT
            CAST(channel_key AS VARCHAR(20))    AS channel_key,
            CAST(channel_name AS VARCHAR(50))   AS channel_name,
            CAST(business_model AS VARCHAR(30)) AS business_model
        FROM (VALUES
            ('Shopify_DTC', 'Shopify Direct-to-Consumer',     'Pure-Play DTC'),
            ('Amazon_FBA',  'Amazon 3P Seller Central (FBA)', 'Marketplace 3P')
        ) AS t(channel_key, channel_name, business_model);

        -- =========================================================
        -- 3. DIM_SKU
        -- =========================================================
        DROP TABLE IF EXISTS gold.dim_sku;

        CREATE TABLE gold.dim_sku AS
        SELECT
            CAST(sku AS VARCHAR(20))           AS sku,
            CAST(product_title AS VARCHAR(80)) AS product_title,
            CAST(category AS VARCHAR(30))      AS category,
            CAST(list_price_usd AS DECIMAL(10,2)) AS list_price_usd
        FROM (VALUES
            ('AG-BED-001', 'Percale Cotton Sheet Set - Queen',  'Textiles', 128.00),
            ('AG-BED-002', 'Linen Duvet Cover - Full/Queen',    'Textiles', 175.00),
            ('AG-LUM-004', 'Ceramic Table Lamp - Terracotta',   'Lighting', 145.00),
            ('AG-CER-012', 'Stoneware Dinnerware Set (16pc)',   'Ceramics', 160.00),
            ('AG-DEC-008', 'Handwoven Wool Throw Pillow',       'Decor',     64.00),
            ('AG-DEC-019', 'Brushed Brass Candleholder Trio',   'Decor',     82.00)
        ) AS t(sku, product_title, category, list_price_usd);

        -- =========================================================
        -- 4. DIM_OPEX_ASSUMPTIONS (Phương án A: Baseline Q3)
        -- =========================================================
        DROP TABLE IF EXISTS gold.dim_opex_assumptions;

        CREATE TABLE gold.dim_opex_assumptions AS
        SELECT
            CAST(entry_date AS DATE)                 AS date_key,
            CAST(channel_key AS VARCHAR(20))         AS channel_key,
            CAST(pnl_tier AS VARCHAR(20))            AS pnl_tier,
            CAST(line_item AS VARCHAR(50))           AS line_item,
            CAST(sort_order AS INT)                  AS sort_order,
            CAST(amount AS DECIMAL(14,2))            AS amount,
            CAST(assumption_note AS VARCHAR(150))    AS assumption_note
        FROM (VALUES
            ('2026-07-01', 'Shopify_DTC', 'CM3',    'Marketing Ad Spend',   40, -551666.67, 'Fixed baseline Q3 acquisition spend (1/3)'),
            ('2026-08-01', 'Shopify_DTC', 'CM3',    'Marketing Ad Spend',   40, -551666.67, 'Fixed baseline Q3 acquisition spend (1/3)'),
            ('2026-09-01', 'Shopify_DTC', 'CM3',    'Marketing Ad Spend',   40, -551666.66, 'Fixed baseline Q3 acquisition spend (1/3 + rounding)'),
            ('2026-07-01', 'Shopify_DTC', 'EBITDA', 'Fixed Overhead (G&A)', 50, -233333.33, 'Fixed enterprise administrative G&A (1/3)'),
            ('2026-08-01', 'Shopify_DTC', 'EBITDA', 'Fixed Overhead (G&A)', 50, -233333.33, 'Fixed enterprise administrative G&A (1/3)'),
            ('2026-09-01', 'Shopify_DTC', 'EBITDA', 'Fixed Overhead (G&A)', 50, -233333.34, 'Fixed enterprise administrative G&A (1/3 + rounding)')
        ) AS t(entry_date, channel_key, pnl_tier, line_item, sort_order, amount, assumption_note);

        -- =========================================================
        -- 4B. DIM_PNL_TEMPLATE (Traditional P&L Matrix Layout)
        -- =========================================================
        DROP TABLE IF EXISTS gold.dim_pnl_template;

        CREATE TABLE gold.dim_pnl_template AS
        SELECT
            CAST(display_order AS INT)              AS display_order,
            CAST(display_label AS VARCHAR(60))      AS display_label,
            CAST(line_item_key AS VARCHAR(50))      AS line_item_key,
            CAST(row_type AS VARCHAR(10))           AS row_type
        FROM (VALUES
            -- 1. Top-line -> Net Sales
            (10, 'Gross Sales',                         'Gross Sales',                       'DETAIL'),
            (11, '  (-) Discounts & Promos',            'Discounts & Promos',                'DETAIL'),
            (12, '  (-) Refunds & Returns',             'Refunds & Returns',                 'DETAIL'),
            (19, 'Net Sales',                           'SUBTOTAL_NET_SALES',                'SUBTOTAL'),

            -- 2. COGS -> CM1
            (20, '  (-) Landed COGS',                   'Landed COGS',                       'DETAIL'),
            (21, '  (-) Damaged Return Scrap Write-Off','Damaged Return Scrap Write-Off',    'DETAIL'),
            (29, 'CM1 (Product Margin)',                'SUBTOTAL_CM1',                      'SUBTOTAL'),

            -- 3. Fulfillment & Gateway -> CM2
            (30, '  (-) Warehouse Pick & Pack',         'Warehouse Pick & Pack',             'DETAIL'),
            (31, '  (-) Outbound Freight',              'Outbound Freight',                  'DETAIL'),
            (32, '  (-) Payment Gateway Fees',          'Payment Gateway Fees',              'DETAIL'),
            (33, '  (-) Reverse Logistics Fees',        'Reverse Logistics Inspection Fees', 'DETAIL'),
            (34, '  (-) Marketplace Referral Fees',     'Marketplace Referral Fees',         'DETAIL'),
            (35, '  (+) Referral Fee Refund',           'Marketplace Referral Fee Refund',   'DETAIL'),
            (36, '  (-) FBA Outbound Fulfillment Fees', 'FBA Outbound Fulfillment Fees',     'DETAIL'),
            (39, 'CM2 (Fulfillment Margin)',            'SUBTOTAL_CM2',                      'SUBTOTAL'),

            -- 4. Marketing -> CM3
            (40, '  (-) Marketing Ad Spend',            'Marketing Ad Spend',                'DETAIL'),
            (49, 'CM3 (Marketing Margin)',              'SUBTOTAL_CM3',                      'SUBTOTAL'),

            -- 5. Overhead & FBA Account Fees -> EBITDA
            (50, '  (-) Fixed Overhead (G&A)',          'Fixed Overhead (G&A)',              'DETAIL'),
            (51, '  (-) FBA Storage Fees',              'FBA Storage Fees',                  'DETAIL'),
            (52, '  (-) FBA Aged Inventory Surcharge',  'FBA Aged Inventory Surcharge',      'DETAIL'),
            (53, '  (-) FBA Inbound Placement Fees',    'FBA Inbound Placement Fees',        'DETAIL'),
            (54, '  (-) FBA Low Inventory Level Fees',  'FBA Low Inventory Level Fees',      'DETAIL'),
            (59, 'EBITDA',                              'SUBTOTAL_EBITDA',                   'SUBTOTAL')
        ) AS t(display_order, display_label, line_item_key, row_type);

        -- =========================================================
        -- 5. FCT_ORDERS_UNIT_ECONOMICS (Shopify DTC - Order Grain)
        -- =========================================================
        DROP TABLE IF EXISTS gold.fct_orders_unit_economics;

        CREATE TABLE gold.fct_orders_unit_economics AS
        WITH lines_summary AS (
            SELECT
                order_id,
                COUNT(DISTINCT sku)                                                  AS unique_sku_count,
                SUM(quantity)                                                        AS total_units_count,
                SUM(gross_line_amount)                                               AS gross_sales_amount,
                SUM(direct_line_discount_amount + prorated_header_discount_amount)   AS total_discounts_amount,
                SUM(net_product_sales_amount)                                        AS net_product_sales_amount,
                SUM(total_mfg_cost_amount)                                           AS total_mfg_cost_amount,
                SUM(total_ocean_freight_amount)                                      AS total_ocean_freight_amount,
                SUM(total_customs_tariff_amount)                                     AS total_customs_tariff_amount,
                SUM(total_landed_cogs_amount)                                        AS total_landed_cogs_amount
            FROM silver.int_shopify_order_lines_cogs
            GROUP BY order_id
        ),
        base_calc AS (
            SELECT
                o.order_id,
                CAST('Shopify_DTC' AS VARCHAR(20))                                   AS channel_key,
                o.customer_id,
                CAST(o.created_at AS DATE)                                           AS order_date,
                o.created_at                                                         AS order_created_at,
                o.financial_status,
                ls.unique_sku_count,
                ls.total_units_count,
                ls.gross_sales_amount,
                ls.total_discounts_amount,
                COALESCE(r.gross_returned_sales_amount, 0.00)                        AS refunds_amount,
                ls.net_product_sales_amount - COALESCE(r.gross_returned_sales_amount, 0.00) AS net_sales_amount,
                ls.total_mfg_cost_amount,
                ls.total_ocean_freight_amount,
                ls.total_customs_tariff_amount,
                ls.total_landed_cogs_amount,
                COALESCE(r.damaged_scrap_writeoff_amount, 0.00)                      AS damaged_scrap_writeoff_amount,
                COALESCE(l.total_box_count, 0)                                       AS total_box_count,
                COALESCE(l.is_split_shipment, CAST(0 AS BIT))                        AS is_split_shipment,
                COALESCE(l.is_multi_origin_split, CAST(0 AS BIT))                    AS is_multi_origin_split,
                l.fulfillment_nodes_list,
                l.max_billed_zone,
                t.gateway,
                COALESCE(t.amount, 0.00)                              AS bnpl_processed_volume,
                CAST(
                    (3.00 + CASE WHEN ls.total_units_count > 1 THEN (ls.total_units_count - 1) * 0.75 ELSE 0.00 END)
                    + (COALESCE(l.total_box_count, 1) * 1.25)
                AS DECIMAL(14,4))                                                    AS warehouse_pick_pack_amount,
                COALESCE(l.total_outbound_shipping_cost_amount, 0.00)                AS outbound_freight_amount,
                COALESCE(t.fee, 0.00)               								AS payment_processing_fees_amount,
                COALESCE(r.restocked_inspection_fee_amount, 0.00)                    AS reverse_logistics_fee_amount,
                CAST(COALESCE(o.total_tax, 0.00) AS DECIMAL(14,4))                   AS sales_tax_collected_amount,
                CAST(COALESCE(o.total_shipping, 0.00) AS DECIMAL(14,4))              AS customer_paid_shipping_amount
            FROM silver.stg_shopify_orders o
            INNER JOIN lines_summary ls                         ON o.order_id = ls.order_id
            LEFT JOIN silver.int_3pl_shipments_summary l        ON o.order_id = l.order_id
            LEFT JOIN silver.int_shopify_transactions_summary t ON o.order_id = t.order_id
            LEFT JOIN silver.int_shopify_refunds_summary r      ON o.order_id = r.order_id
        )
        SELECT
            *,
            (net_sales_amount - total_landed_cogs_amount - damaged_scrap_writeoff_amount) AS cm1_product_margin_amount,
            (net_sales_amount - total_landed_cogs_amount - damaged_scrap_writeoff_amount)
                - warehouse_pick_pack_amount
                - outbound_freight_amount
                - payment_processing_fees_amount
                - reverse_logistics_fee_amount AS cm2_fulfillment_margin_amount
        FROM base_calc;

        -- =========================================================
        -- 6. FCT_PNL_LEDGER (Omnichannel DTC + FBA)
        -- =========================================================
        DROP TABLE IF EXISTS gold.fct_pnl_ledger;

        CREATE TABLE gold.fct_pnl_ledger AS
        -- DTC theo order_date
        SELECT order_date AS date_key, CAST('Shopify_DTC' AS VARCHAR(20)) AS channel_key,
               CAST('Net Sales' AS VARCHAR(20)) AS pnl_tier, CAST('Gross Sales' AS VARCHAR(50)) AS line_item,
               CAST(10 AS INT) AS sort_order, CAST(SUM(gross_sales_amount) AS DECIMAL(14,4)) AS amount,
               CAST('dtc_orders' AS VARCHAR(30)) AS source_table
        FROM gold.fct_orders_unit_economics GROUP BY order_date
        UNION ALL
        SELECT order_date, CAST('Shopify_DTC' AS VARCHAR(20)), CAST('Net Sales' AS VARCHAR(20)),
               CAST('Discounts & Promos' AS VARCHAR(50)), 11, CAST(-SUM(total_discounts_amount) AS DECIMAL(14,4)),
               CAST('dtc_orders' AS VARCHAR(30))
        FROM gold.fct_orders_unit_economics GROUP BY order_date
        UNION ALL
        SELECT order_date, CAST('Shopify_DTC' AS VARCHAR(20)), CAST('CM1' AS VARCHAR(20)),
               CAST('Landed COGS' AS VARCHAR(50)), 20, CAST(-SUM(total_landed_cogs_amount) AS DECIMAL(14,4)),
               CAST('dtc_orders' AS VARCHAR(30))
        FROM gold.fct_orders_unit_economics GROUP BY order_date
        UNION ALL
        SELECT order_date, CAST('Shopify_DTC' AS VARCHAR(20)), CAST('CM2' AS VARCHAR(20)),
               CAST('Warehouse Pick & Pack' AS VARCHAR(50)), 30, CAST(-SUM(warehouse_pick_pack_amount) AS DECIMAL(14,4)),
               CAST('dtc_orders' AS VARCHAR(30))
        FROM gold.fct_orders_unit_economics GROUP BY order_date
        UNION ALL
        SELECT order_date, CAST('Shopify_DTC' AS VARCHAR(20)), CAST('CM2' AS VARCHAR(20)),
               CAST('Outbound Freight' AS VARCHAR(50)), 31, CAST(-SUM(outbound_freight_amount) AS DECIMAL(14,4)),
               CAST('dtc_orders' AS VARCHAR(30))
        FROM gold.fct_orders_unit_economics GROUP BY order_date
        UNION ALL
        SELECT order_date, CAST('Shopify_DTC' AS VARCHAR(20)), CAST('CM2' AS VARCHAR(20)),
               CAST('Payment Gateway Fees' AS VARCHAR(50)), 32, CAST(-SUM(payment_processing_fees_amount) AS DECIMAL(14,4)),
               CAST('dtc_orders' AS VARCHAR(30))
        FROM gold.fct_orders_unit_economics GROUP BY order_date

        -- DTC Refunds, Scrap & Reverse Fee theo refund_date
        UNION ALL
        SELECT CAST(r.refund_date AS DATE), CAST('Shopify_DTC' AS VARCHAR(20)), CAST('Net Sales' AS VARCHAR(20)),
               CAST('Refunds & Returns' AS VARCHAR(50)), 12,
               CAST(-SUM(CAST(olr.subtotal AS DECIMAL(14,4))) AS DECIMAL(14,4)),
               CAST('dtc_refunds' AS VARCHAR(30))
        FROM raw.raw_shopify_refunds r
        INNER JOIN silver.stg_shopify_orders o            ON r.order_id = o.order_id
        INNER JOIN raw.raw_shopify_order_line_refunds olr ON r.refund_id = olr.refund_id
        GROUP BY CAST(r.refund_date AS DATE)
        UNION ALL
        SELECT CAST(r.refund_date AS DATE), CAST('Shopify_DTC' AS VARCHAR(20)), CAST('CM1' AS VARCHAR(20)),
               CAST('Damaged Return Scrap Write-Off' AS VARCHAR(50)), 21,
               CAST(-SUM(CASE WHEN LOWER(olr.restock_type) = 'no_restock'
                              THEN CAST(olr.quantity AS INT) * c.unit_landed_cogs
                              ELSE CAST(0.00 AS DECIMAL(14,4)) END) AS DECIMAL(14,4)),
               CAST('dtc_refunds' AS VARCHAR(30))
        FROM raw.raw_shopify_refunds r
        INNER JOIN silver.stg_shopify_orders o            ON r.order_id = o.order_id
        INNER JOIN raw.raw_shopify_order_line_refunds olr ON r.refund_id = olr.refund_id
        INNER JOIN silver.int_shopify_order_lines_cogs c  ON olr.order_line_id = c.order_line_id
        GROUP BY CAST(r.refund_date AS DATE)
        UNION ALL
        SELECT CAST(r.refund_date AS DATE), CAST('Shopify_DTC' AS VARCHAR(20)), CAST('CM2' AS VARCHAR(20)),
               CAST('Reverse Logistics Inspection Fees' AS VARCHAR(50)), 33,
               CAST(-SUM(CASE WHEN LOWER(olr.restock_type) = 'return'
                              THEN CAST(4.50 AS DECIMAL(14,4))
                              ELSE CAST(0.00 AS DECIMAL(14,4)) END) AS DECIMAL(14,4)),
               CAST('dtc_refunds' AS VARCHAR(30))
        FROM raw.raw_shopify_refunds r
        INNER JOIN silver.stg_shopify_orders o            ON r.order_id = o.order_id
        INNER JOIN raw.raw_shopify_order_line_refunds olr ON r.refund_id = olr.refund_id
        GROUP BY CAST(r.refund_date AS DATE)

        -- Amazon FBA Settlement Events
        UNION ALL
        SELECT posted_date, CAST('Amazon_FBA' AS VARCHAR(20)),
               CAST(CASE
                   WHEN transaction_type = 'Order'  AND amount_description IN ('Principal','CouponDiscount') THEN 'Net Sales'
                   WHEN transaction_type = 'Refund' AND amount_description = 'Principal'                     THEN 'Net Sales'
                   WHEN transaction_type IN ('Order','Refund') AND amount_description = 'Commission'         THEN 'CM2'
                   WHEN transaction_type = 'Order'  AND amount_description = 'FBAWeightBasedFee'             THEN 'CM2'
                   ELSE 'UNMAPPED'
               END AS VARCHAR(20)),
               CAST(CASE
                   WHEN transaction_type = 'Order'  AND amount_description = 'Principal'         THEN 'Gross Sales'
                   WHEN transaction_type = 'Order'  AND amount_description = 'CouponDiscount'    THEN 'Discounts & Promos'
                   WHEN transaction_type = 'Refund' AND amount_description = 'Principal'         THEN 'Refunds & Returns'
                   WHEN transaction_type = 'Order'  AND amount_description = 'Commission'        THEN 'Marketplace Referral Fees'
                   WHEN transaction_type = 'Refund' AND amount_description = 'Commission'        THEN 'Marketplace Referral Fee Refund'
                   WHEN transaction_type = 'Order'  AND amount_description = 'FBAWeightBasedFee' THEN 'FBA Outbound Fulfillment Fees'
                   ELSE 'UNMAPPED'
               END AS VARCHAR(50)),
               CASE
                   WHEN transaction_type = 'Order'  AND amount_description = 'Principal'         THEN 10
                   WHEN transaction_type = 'Order'  AND amount_description = 'CouponDiscount'    THEN 11
                   WHEN transaction_type = 'Refund' AND amount_description = 'Principal'         THEN 12
                   WHEN transaction_type = 'Order'  AND amount_description = 'Commission'        THEN 34
                   WHEN transaction_type = 'Refund' AND amount_description = 'Commission'        THEN 35
                   WHEN transaction_type = 'Order'  AND amount_description = 'FBAWeightBasedFee' THEN 36
                   ELSE 99
               END,
               CAST(SUM(amount) AS DECIMAL(14,4)),
               CAST('fba_settlement' AS VARCHAR(30))
        FROM silver.stg_amazon_settlement_events
        GROUP BY posted_date, transaction_type, amount_description

        -- Amazon FBA Landed COGS (SCD Type 2)
        UNION ALL
        SELECT e.posted_date, CAST('Amazon_FBA' AS VARCHAR(20)), CAST('CM1' AS VARCHAR(20)),
               CAST('Landed COGS' AS VARCHAR(50)), 20,
               CAST(-SUM(e.quantity * c.unit_landed_cogs) AS DECIMAL(14,4)),
               CAST('fba_cogs_erp' AS VARCHAR(30))
        FROM silver.stg_amazon_settlement_events e
        LEFT JOIN silver.stg_erp_cogs_history c
            ON e.sku = c.sku
           AND e.posted_date BETWEEN c.effective_start_date AND c.effective_end_date
        WHERE e.transaction_type = 'Order' AND e.amount_description = 'Principal'
        GROUP BY e.posted_date

        -- Amazon FBA Account-level Service Fees (EBITDA)
        UNION ALL
        SELECT posted_date, CAST('Amazon_FBA' AS VARCHAR(20)), CAST('EBITDA' AS VARCHAR(20)),
               CAST(CASE fee_type
                   WHEN 'FBAInventoryStorageFee' THEN 'FBA Storage Fees'
                   WHEN 'AgedInventorySurcharge' THEN 'FBA Aged Inventory Surcharge'
                   WHEN 'InboundPlacementFee'    THEN 'FBA Inbound Placement Fees'
                   WHEN 'LowInventoryLevelFee'   THEN 'FBA Low Inventory Level Fees'
                   ELSE 'UNMAPPED'
               END AS VARCHAR(50)),
               CASE fee_type
                   WHEN 'FBAInventoryStorageFee' THEN 51
                   WHEN 'AgedInventorySurcharge' THEN 52
                   WHEN 'InboundPlacementFee'    THEN 53
                   WHEN 'LowInventoryLevelFee'   THEN 54
                   ELSE 99
               END,
               CAST(SUM(amount) AS DECIMAL(14,4)),
               CAST('fba_service_fees' AS VARCHAR(30))
        FROM silver.stg_amazon_financial_service_fees
        GROUP BY posted_date, fee_type

        -- OpEx Assumptions
        UNION ALL
        SELECT date_key, channel_key, pnl_tier, line_item, sort_order,
               CAST(amount AS DECIMAL(14,4)), CAST('opex_assumptions' AS VARCHAR(30))
        FROM gold.dim_opex_assumptions;

        -- =========================================================
        -- 7. OPTIONAL QA RECONCILIATION OUTPUT
        -- =========================================================
        IF @run_qa = 1
        BEGIN
            SELECT
                'fba_settlement' AS check_item,
                (SELECT ROUND(SUM(amount), 2) FROM raw.raw_amazon_settlement_events) AS raw_total,
                (SELECT ROUND(SUM(amount), 2) FROM gold.fct_pnl_ledger WHERE source_table = 'fba_settlement') AS gold_total
            UNION ALL
            SELECT
                'fba_service_fees',
                (SELECT ROUND(SUM(amount), 2) FROM raw.raw_amazon_financial_service_fees),
                (SELECT ROUND(SUM(amount), 2) FROM gold.fct_pnl_ledger WHERE source_table = 'fba_service_fees')
            UNION ALL
            SELECT
                'dtc_total_cm2_all_dates',
                (SELECT ROUND(SUM(cm2_fulfillment_margin_amount), 2) FROM gold.fct_orders_unit_economics),
                (SELECT ROUND(SUM(amount), 2) FROM gold.fct_pnl_ledger WHERE channel_key = 'Shopify_DTC' AND pnl_tier IN ('Net Sales','CM1','CM2'));
        END
    END TRY
    BEGIN CATCH
        -- Đẩy lỗi ra ngoài để Fabric Data Pipeline bắt được trạng thái Failed
        THROW;
    END CATCH
END;

GO