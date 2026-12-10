<div align="center">
  <img src="assets/logo_aether_goods.png" alt="Aether Goods Logo" width="140" />
  <h1>Aether Goods — Omnichannel E-Commerce P&L & Margin Diagnostic Platform</h1>
  <p>
    <strong>End-to-End 5-Tier Managerial P&amp;L, Direct Lake Semantic Modeling &amp; Operational Unit Economics</strong>
  </p>
  <p>
    <a href="README.md"><strong>English</strong></a> · <a href="README_vi.md">Tiếng Việt</a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Microsoft%20Fabric-Completed-0078D4?style=flat-square&logo=microsoft" alt="Microsoft Fabric" />
    <img src="https://img.shields.io/badge/Power%20BI-Direct%20Lake%20%7C%20TMDL%20%7C%20PBIR-F2C811?style=flat-square&logo=powerbi&logoColor=black" alt="Power BI" />
    <img src="https://img.shields.io/badge/GCP%20%7C%20BigQuery%20%7C%20Dataform-In%20Progress-4285F4?style=flat-square&logo=googlecloud" alt="GCP" />
    <img src="https://img.shields.io/badge/Reconciliation%20Variance-%240.00-2EA043?style=flat-square" alt="Zero Variance" />
  </p>
</div>

---

## 1. Business Context & Problem Statement

**Aether Goods** is a US omnichannel Home Goods & Decor brand (~$25M annual GMV run rate) selling across **Shopify Direct-to-Consumer (DTC)** and **Amazon 3P Seller Central (FBA)**, supported by a bi-coastal 3PL fulfillment network (`ONT1_CA` in California and `EWR1_NJ` in New Jersey).

Relying on raw storefront dashboards and top-line proxies (Gross Sales, platform ROAS) masks severe margin erosion caused by six real-world e-commerce data and operational traps:
1. **Webhook Duplication & Test Orders:** At-least-once webhook retries and internal `bogus` QA transactions inflating top-line revenue.
2. **Refund Timing Cutoff & Damaged Scrap:** Unreconciled return lags and `no_restock` damaged returns requiring 100% Landed COGS write-offs at CM1.
3. **SCD Type 2 Landed COGS Inflation:** Mid-quarter manufacturing and ocean freight step-ups (+18.4%) requiring point-in-time cost matching.
4. **3PL Stockout-Induced Zone Jumping & Split Shipments:** West Coast (`ONT1_CA`) stockouts forcing cross-country Zone 7–8 shipments from `EWR1_NJ` and multi-box splits.
5. **Hidden BNPL Payment Gateway Drag:** High-take-rate Buy Now, Pay Later financing (`Affirm`, `Klarna` at 5.9%–6.5% + $0.30 on gross checkout including tax & shipping) vs. standard credit cards (`2.9% + $0.30`).
6. **Multi-Channel Fee Harmonization:** Unifying Shopify DTC order-grain economics with Amazon SP-API event-ledger settlement fees and account-level FBA overhead.

This repository implements an auditable, **5-Tier Managerial Contribution Margin P&L** (`Gross Sales → Net Sales → CM1 → CM2 → CM3 → EBITDA`) engineered to reconcile to **`$0.00` variance** between raw transactional sources, warehouse SQL, and executive BI.

---

## 2. End-to-End Architecture

```text
[9 Raw Parquet Sources] (Shopify DTC, Amazon FBA, 3PL Shipments, ERP COGS)
        │
        ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    MICROSOFT FABRIC (Completed)                         │
│  Bronze (raw.*)      : 9 Raw Tables via Copy Job / Lakehouse / Notebook │
│  Silver (silver.*)   : 9 T-SQL Views (5 stg_* + 4 int_*)                │
│                        • Deduplication, SCD2 COGS join, 3PL rollup      │
│  Gold (gold.*)       : Star Schema (7 Tables) + usp_refresh_pnl_mart    │
│                        • fct_pnl_ledger & fct_orders_unit_economics     │
│  Semantic Model      : Direct Lake (sm_aether_goods_pnl, TMDL)          │
│  BI Layer            : 3-Page Power BI Report (PBIR)                    │
└─────────────────────────────────────────────────────────────────────────┘
        │
        ▼  (Cross-Cloud Parity — Next Milestone)
┌─────────────────────────────────────────────────────────────────────────┐
│             GOOGLE CLOUD PLATFORM (Planned / In Progress)               │
│  GCS → BigQuery (Bronze) → Dataform (Silver/Gold) → Looker Studio       │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Q3 2026 Verified Financial Baseline (`All Channels`)

All figures below are reconciled to **`$0.00` variance** between `wh_ecommerce` (T-SQL) and Power BI Direct Lake (`Is Q3? = True`):

| P&L Tier | Q3 2026 Actual | % of Net Sales | Key Diagnostic Signal |
| :--- | :---: | :---: | :--- |
| **Gross Sales** | `$10,719,246` | `119.2%` | Sticker value before promos & returns |
| **Net Sales** | **`$8,995,244`** | **`100.0%`** | True recognized top-line revenue |
| **CM1 (Product Margin)** | **`$5,297,027`** | **`58.9%`** | Landed COGS surged from `-32.1%` (Jul) → `-53.6%` (Sep) |
| **CM2 (Fulfillment Margin)** | **`$2,894,185`** | **`32.2%`** | Outbound Freight rose from `-11.5%` (Jul) → `-20.5%` (Sep) |
| **CM3 (Marketing Margin)** | **`$1,239,185`** | **`13.8%`** | Turned **negative in September (`-$216,316`, `-8.0%`)** |
| **EBITDA** | **`$503,546.77`** | **`5.6%`** | Net operating profit after G&A (`$700K`) & FBA account fees |

### Key Marketing & DTC Operational Drivers (Q3 2026)
* **Marketing Efficiency:** `POAS = 1.75x` (`CM2 / Ad Spend`), `Breakeven ROAS = 3.11x`, `Blended MER = 5.44x`.
* **Shopify DTC Scale:** `44,500` validated orders | Avg Fulfillment Cost / Order: **`$36.04`**.
* **3PL Fulfillment Drift (Week 31–32 Stockout):** `Split Shipment % = 6.70%`, `Zone 7–8 Share % = 15.38%`. Multi-origin split orders (`EWR1_NJ, ONT1_CA`) more than doubled per-order fulfillment cost and compressed CM2%.
* **BNPL Margin Drag:** `Affirm` & `Klarna` accounted for **`38.04%`** of DTC orders, incurring effective gateway fees of **`7.65%–8.19%`** of Net Sales (vs. **`3.77%`** for `shopify_payments`) and dragging DTC CM2% down to **`24.84%–25.33%`** (vs. **`29.43%`**).

---

## 4. Power BI 3-Page Executive Report

1. **Page 1 — Traditional 5-Tier P&L Statement:** CFO-ready P&L matrix powered by a disconnected `gold.dim_pnl_template` and `SWITCH()` DAX architecture, featuring monthly actuals, `% of Net Sales`, `Q3 Total`, and dynamic channel filtering.
2. **Page 2 — 5-Tier Waterfall & Margin Trends:** End-to-end Gross Sales → EBITDA waterfall (`row_type = 'DETAIL'`), POAS / Breakeven ROAS / Blended MER KPI cards, monthly margin compression lines, and channel EBITDA drift.
3. **Page 3 — DTC Operational Margin Drivers:** Order-grain diagnostics (`Shopify DTC Only`) isolating warehouse node efficiency (`ONT1_CA` vs. `EWR1_NJ` vs. split), weekly Zone 7–8 & freight spikes, and BNPL payment gateway fee drag.

| Page 1: Traditional P&L | Page 2: Waterfall & Trends | Page 3: DTC Operational Drivers |
| :---: | :---: | :---: |
| ![Page 1 P&L](assets/page1_pnl.png) | ![Page 2 Waterfall](assets/page2_waterfall.png) | ![Page 3 DTC Drivers](assets/page3_dtc_drivers.png) |

---

## 5. Repository Structure

```text
us-ecom-analytics-aether-goods/
├── fabric/                                      # Microsoft Fabric Git Integration root
│   ├── wh_ecommerce.Warehouse/                  # SQL Database Project (9 raw, 9 silver views, 7 gold tables, 1 SP)
│   ├── sm_aether_goods_pnl.SemanticModel/       # Direct Lake Semantic Model (TMDL format)
│   ├── report_3page_aether_goods.Report/        # 3-Page Power BI Report (PBIR JSON format)
│   ├── lh_ecommerce.Lakehouse/                  # Bronze Lakehouse metadata
│   ├── import_raw.CopyJob/                      # Raw Parquet ingestion job
│   ├── import_order_lines.Dataflow/             # Dataflow Gen2 ingestion
│   └── nb_import_tables.Notebook/               # Spark ingestion notebook
├── gcp/                                         # BigQuery + Dataform implementation (Upcoming)
├── raw/                                         # 9 synthetic Parquet source files (~6.2 MB total)
├── data_generator/                              # Python script to generate dirty synthetic Parquet data
├── reports/                                     # Exported .pbix (live connection), .pdf & diagnostic reports
├── assets/                                      # Dashboard screenshots & Aether Goods brand logo
├── README.md                                    # English documentation
└── README.vi.md                                 # Vietnamese documentation
```

---

## 6. How to Reproduce (Microsoft Fabric)

1. **Ingest Raw Data:** Upload the 9 `.parquet` files from `/raw` into `lh_ecommerce` (Lakehouse) and run the ingestion jobs (`import_raw`, `nb_import_tables`) to populate the `raw.*` tables in `wh_ecommerce`.
2. **Deploy Warehouse Logic:** Deploy `fabric/wh_ecommerce.Warehouse` via Fabric Git Integration, then execute:
   ```sql
   EXEC gold.usp_refresh_pnl_mart;
   ```
3. **Open Semantic Model & Report:** Sync `sm_aether_goods_pnl` (Direct Lake) and `report_3page_aether_goods` in your Fabric Workspace, verify `Is Q3? = True`, and confirm Q3 EBITDA equals **`$503,546.77`**.
