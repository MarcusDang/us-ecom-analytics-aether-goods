#!/usr/bin/env python3
"""
Aether Goods — Omnichannel E-Commerce Synthetic Data Engine (Q3 2026)
Generates 9 canonical raw tables (Parquet-only, Snappy compressed):
  - 1 ERP SCD Type 2 Landed COGS table
  - 5 Shopify DTC transactional tables (excluding order_adjustments)
  - 1 Bi-Coastal 3PL Fulfillment table
  - 2 Amazon Seller Central (FBA 3P) Financial Events & Service Fees tables

Preserves all 6 deterministic GAAP accounting traps & data-pipeline anomalies
across DTC/3PL/ERP while adding Amazon FBA 3P for Omnichannel unification.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from faker import Faker

# =============================================================================
# 1. GLOBAL CONFIGURATION & DETERMINISM
# =============================================================================
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
Faker.seed(SEED)
fake = Faker("en_US")

OUTPUT_DIR = Path("./data/raw")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Time horizon: Q3 2026 (UTC)
Q3_START = datetime(2026, 7, 1, 0, 0, 0, tzinfo=timezone.utc)
Q3_END = datetime(2026, 9, 30, 23, 59, 59, tzinfo=timezone.utc)
Q3_TOTAL_SECONDS = int((Q3_END - Q3_START).total_seconds())

# Volume & Trap Parameters (Shopify DTC — Unchanged)
BASELINE_ORDERS = 44_500          # ~44,000 - 45,000 baseline DTC orders
WEBHOOK_DUPLICATE_COUNT = 420     # Trap 1A
QA_TEST_ORDER_COUNT = 85          # Trap 1B
CA_STOCKOUT_START = datetime(2026, 8, 1, 0, 0, 0, tzinfo=timezone.utc)  # Trap 5
VIP_PROMO_START = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)    # Trap 2
VIP_DISCOUNT_RATE = 0.25

# Volume & Commercial Parameters (Amazon FBA 3P)
AMAZON_FBA_ORDERS = 12_000        # Q3 2026 Amazon 3P volume (~$1.7M-$1.9M GMV)
AMAZON_REFERRAL_FEE_RATE = 0.15   # Standard 15% US Home & Living referral fee
AMAZON_COUPON_PROMO_RATE = 0.08   # 8% of FBA orders redeem a 10% clip coupon
AMAZON_COUPON_DISCOUNT_PCT = 0.10

# Fulfillment & Financial Constants (DTC 3PL — Unchanged)
FREE_SHIPPING_THRESHOLD = 100.00
STANDARD_SHIPPING_FEE = 8.50
DIM_DIVISOR = 139.0
RESIDENTIAL_SURCHARGE = 3.85
PICK_PACK_BASE = 3.20             # 2026 US 3PL median first-item pick & pack
PICK_PACK_ADDL_UNIT = 0.50        # 2026 US 3PL additional unit pick

# =============================================================================
# 2. CATALOG & ERP LANDED COGS (SCD TYPE 2)
# =============================================================================
CATALOG = [
    {
        "sku": "AG-BED-001",
        "name": "Percale Cotton Sheet Set - Queen",
        "category": "Textiles",
        "product_id": 700101,
        "variant_id": 800101,
        "retail_price": 128.00,
        "weight_lbs": 4.1,
        "length_in": 14.0,
        "width_in": 10.0,
        "height_in": 4.0,
        "baseline_cogs_pct": 0.305,
        "demand_weight": 0.22,
        "return_rate": 0.142,
        "scrap_rate": 0.08,
    },
    {
        "sku": "AG-BED-002",
        "name": "Linen Duvet Cover - Full/Queen",
        "category": "Textiles",
        "product_id": 700102,
        "variant_id": 800102,
        "retail_price": 175.00,
        "weight_lbs": 4.8,
        "length_in": 16.0,
        "width_in": 12.0,
        "height_in": 5.0,
        "baseline_cogs_pct": 0.312,
        "demand_weight": 0.17,
        "return_rate": 0.142,
        "scrap_rate": 0.08,
    },
    {
        "sku": "AG-LUM-004",
        "name": "Ceramic Table Lamp - Terracotta",
        "category": "Lighting",
        "product_id": 700103,
        "variant_id": 800103,
        "retail_price": 145.00,
        "weight_lbs": 7.5,
        "length_in": 18.0,
        "width_in": 14.0,
        "height_in": 14.0,
        "baseline_cogs_pct": 0.318,
        "demand_weight": 0.14,
        "return_rate": 0.095,
        "scrap_rate": 0.18,
    },
    {
        "sku": "AG-CER-012",
        "name": "Stoneware Dinnerware Set 16pc",
        "category": "Ceramics",
        "product_id": 700104,
        "variant_id": 800104,
        "retail_price": 160.00,
        "weight_lbs": 15.8,
        "length_in": 20.0,
        "width_in": 16.0,
        "height_in": 12.0,
        "baseline_cogs_pct": 0.315,
        "demand_weight": 0.15,
        "return_rate": 0.118,
        "scrap_rate": 0.45,  # Logic Trap 4B: 45% damaged in transit -> no_restock
    },
    {
        "sku": "AG-DEC-008",
        "name": "Handwoven Wool Throw Pillow",
        "category": "Decor",
        "product_id": 700105,
        "variant_id": 800105,
        "retail_price": 64.00,
        "weight_lbs": 1.9,
        "length_in": 12.0,
        "width_in": 12.0,
        "height_in": 4.0,
        "baseline_cogs_pct": 0.300,
        "demand_weight": 0.18,
        "return_rate": 0.065,
        "scrap_rate": 0.05,
    },
    {
        "sku": "AG-DEC-019",
        "name": "Brushed Brass Candleholder Trio",
        "category": "Decor",
        "product_id": 700106,
        "variant_id": 800106,
        "retail_price": 82.00,
        "weight_lbs": 3.1,
        "length_in": 10.0,
        "width_in": 8.0,
        "height_in": 6.0,
        "baseline_cogs_pct": 0.308,
        "demand_weight": 0.14,
        "return_rate": 0.065,
        "scrap_rate": 0.05,
    },
]

CATALOG_BY_SKU = {item["sku"]: item for item in CATALOG}
SKUS = [item["sku"] for item in CATALOG]
SKU_PROBS = np.array([item["demand_weight"] for item in CATALOG], dtype=float)
SKU_PROBS /= SKU_PROBS.sum()

CA_STOCKOUT_SKUS = {"AG-BED-001", "AG-BED-002", "AG-LUM-004"}

# US State Geography, Sales Tax Nexus (~7.25% weighted average), Zip Prefixes, and Regional Node Mapping
US_STATES = [
    # (state, region, weight, tax_rate, zip_prefix, default_zone_from_primary, zone_from_ewr)
    ("CA", "WEST",    0.155, 0.0825, "90", 2, 8),
    ("WA", "WEST",    0.045, 0.0850, "98", 3, 8),
    ("OR", "WEST",    0.025, 0.0000, "97", 3, 8),
    ("AZ", "WEST",    0.035, 0.0760, "85", 2, 7),
    ("NV", "WEST",    0.020, 0.0810, "89", 2, 8),
    ("CO", "WEST",    0.035, 0.0720, "80", 4, 7),
    ("UT", "WEST",    0.020, 0.0710, "84", 3, 7),
    ("TX", "CENTRAL", 0.095, 0.0775, "75", 5, 5),
    ("IL", "CENTRAL", 0.055, 0.0800, "60", 5, 4),
    ("OH", "CENTRAL", 0.040, 0.0725, "43", 4, 4),
    ("MN", "CENTRAL", 0.025, 0.0750, "55", 5, 5),
    ("TN", "CENTRAL", 0.025, 0.0850, "37", 4, 4),
    ("NY", "EAST",    0.090, 0.0800, "10", 2, 2),
    ("NJ", "EAST",    0.045, 0.0663, "07", 2, 2),
    ("FL", "EAST",    0.075, 0.0680, "33", 4, 4),
    ("PA", "EAST",    0.045, 0.0650, "19", 2, 2),
    ("MA", "EAST",    0.040, 0.0625, "02", 2, 2),
    ("GA", "EAST",    0.040, 0.0730, "30", 4, 4),
    ("NC", "EAST",    0.040, 0.0700, "27", 3, 3),
    ("VA", "EAST",    0.030, 0.0575, "22", 3, 3),
    ("MD", "EAST",    0.020, 0.0600, "21", 2, 2),
]

STATE_WEIGHTS = np.array([s[2] for s in US_STATES], dtype=float)
STATE_WEIGHTS /= STATE_WEIGHTS.sum()

# Amazon Bi-Weekly Settlement Cycles (incorporating DD+7 reserve spillover into Oct/Nov)
AMAZON_SETTLEMENT_CYCLES = [
    (20260714, datetime(2026, 7, 14, 23, 59, 59, tzinfo=timezone.utc)),
    (20260728, datetime(2026, 7, 28, 23, 59, 59, tzinfo=timezone.utc)),
    (20260811, datetime(2026, 8, 11, 23, 59, 59, tzinfo=timezone.utc)),
    (20260825, datetime(2026, 8, 25, 23, 59, 59, tzinfo=timezone.utc)),
    (20260908, datetime(2026, 9, 8, 23, 59, 59, tzinfo=timezone.utc)),
    (20260922, datetime(2026, 9, 22, 23, 59, 59, tzinfo=timezone.utc)),
    (20261006, datetime(2026, 10, 6, 23, 59, 59, tzinfo=timezone.utc)),
    (20261020, datetime(2026, 10, 20, 23, 59, 59, tzinfo=timezone.utc)),
    (20261103, datetime(2026, 11, 3, 23, 59, 59, tzinfo=timezone.utc)),
    (20261117, datetime(2026, 11, 17, 23, 59, 59, tzinfo=timezone.utc)),
]


# =============================================================================
# 3. HELPER FUNCTIONS (ERP, 3PL, AMAZON FBA)
# =============================================================================
def build_erp_cogs_history() -> pd.DataFrame:
    """Build SCD Type 2 ERP landed COGS table with +18.4% mid-quarter ocean freight shock."""
    rows = []
    cogs_id = 1
    for item in CATALOG:
        base_landed = round(item["retail_price"] * item["baseline_cogs_pct"], 2)
        mfg_cost = round(base_landed * 0.76, 2)
        tariff_cost = round(base_landed * 0.10, 2)
        ocean_freight_a = round(base_landed - mfg_cost - tariff_cost, 2)

        # Batch A: 2026-01-01 to 2026-08-14
        rows.append(
            {
                "cogs_id": cogs_id,
                "sku": item["sku"],
                "unit_mfg_cost": mfg_cost,
                "unit_ocean_freight": ocean_freight_a,
                "unit_customs_tariff": tariff_cost,
                "landed_unit_cost": round(mfg_cost + ocean_freight_a + tariff_cost, 2),
                "effective_start_date": "2026-01-01",
                "effective_end_date": "2026-08-14",
                "is_current": False,
            }
        )
        cogs_id += 1

        # Batch B: 2026-08-15 to 9999-12-31 (+18.4% exact landed_unit_cost inflation via ocean freight)
        inflated_landed = round(base_landed * 1.184, 2)
        ocean_freight_b = round(inflated_landed - mfg_cost - tariff_cost, 2)
        rows.append(
            {
                "cogs_id": cogs_id,
                "sku": item["sku"],
                "unit_mfg_cost": mfg_cost,
                "unit_ocean_freight": ocean_freight_b,
                "unit_customs_tariff": tariff_cost,
                "landed_unit_cost": round(mfg_cost + ocean_freight_b + tariff_cost, 2),
                "effective_start_date": "2026-08-15",
                "effective_end_date": "9999-12-31",
                "is_current": True,
            }
        )
        cogs_id += 1

    return pd.DataFrame(rows)


def compute_freight_charge(billed_weight: int, zone: int, rng: np.random.Generator) -> float:
    """
    Commercial parcel freight rate curve calibrated to US Postal Zones 2-8.
    - Zones 2-3 (local/regional): ~$8.50 - $12.50
    - Zones 4-5 (mid-country): ~$12.00 - $18.00
    - Zones 7-8 (transcontinental NJ -> West Coast): ~$28.50 - $38.00+
    """
    noise = float(rng.uniform(-0.45, 0.45))
    if zone <= 3:
        base = 7.40 + (0.38 * billed_weight) + (0.65 * (zone - 2)) + noise
        return round(max(7.25, base), 2)
    elif zone <= 5:
        base = 9.80 + (0.55 * billed_weight) + (1.10 * (zone - 4)) + noise
        return round(max(10.50, base), 2)
    else:
        # Zone 7/8 transcontinental surge (Trap 5)
        base = 24.80 + (0.62 * billed_weight) + (2.10 * (zone - 7)) + noise
        return round(max(28.50, min(base, 44.00)), 2)


def build_shipment_record(
    shipment_id: str,
    order_id: int,
    origin_wh: str,
    dest_zip: str,
    zone: int,
    items: list[dict[str, Any]],
    created_at: datetime,
    rng: np.random.Generator,
) -> dict[str, Any]:
    """Assemble physical package dimensions, DIM weight, surcharges, and 3PL pick-pack fees."""
    total_units = sum(i["quantity"] for i in items)
    scale_weight = round(
        sum(CATALOG_BY_SKU[i["sku"]]["weight_lbs"] * i["quantity"] for i in items) + 0.45, 2
    )

    lengths = [CATALOG_BY_SKU[i["sku"]]["length_in"] for i in items]
    widths = [CATALOG_BY_SKU[i["sku"]]["width_in"] for i in items]
    heights = [CATALOG_BY_SKU[i["sku"]]["height_in"] * i["quantity"] for i in items]
    pkg_l = round(max(lengths), 2)
    pkg_w = round(max(widths), 2)
    pkg_h = round(max(heights) + 0.55 * (sum(heights) - max(heights)), 2)

    dim_weight = round((pkg_l * pkg_w * pkg_h) / DIM_DIVISOR, 2)
    billed_weight = int(math.ceil(max(scale_weight, dim_weight)))

    base_freight = compute_freight_charge(billed_weight, zone, rng)
    fuel_surcharge = round(float(rng.uniform(2.10, 3.40)), 2)
    pick_pack = round(PICK_PACK_BASE + max(0, total_units - 1) * PICK_PACK_ADDL_UNIT, 2)

    tier = "UPS_GROUND_COMMERCIAL" if billed_weight >= 5 else "USPS_GROUND_ADVANTAGE"
    shipped_at = created_at + timedelta(hours=int(rng.integers(4, 37)), minutes=int(rng.integers(0, 60)))

    return {
        "shipment_id": shipment_id,
        "order_id": order_id,
        "origin_warehouse_code": origin_wh,
        "destination_postal_code": dest_zip,
        "carrier_service_tier": tier,
        "actual_scale_weight_lbs": scale_weight,
        "package_length_in": pkg_l,
        "package_width_in": pkg_w,
        "package_height_in": pkg_h,
        "dimensional_weight_lbs": dim_weight,
        "billed_zone": zone,
        "base_freight_charge": base_freight,
        "fuel_surcharge": fuel_surcharge,
        "residential_surcharge": RESIDENTIAL_SURCHARGE,
        "peak_surcharge": 0.00,
        "pick_pack_fee": pick_pack,
        "shipped_at": shipped_at,
    }


def compute_fba_weight_based_fee(item_meta: dict[str, Any], qty: int) -> float:
    """
    2026 US Amazon FBA per-unit outbound fulfillment fee based on shipping weight
    (max of actual weight vs. DIM weight using divisor 139.0).
    """
    dim_wt = (item_meta["length_in"] * item_meta["width_in"] * item_meta["height_in"]) / DIM_DIVISOR
    shipping_wt = math.ceil(max(item_meta["weight_lbs"], dim_wt))
    max_side = max(item_meta["length_in"], item_meta["width_in"], item_meta["height_in"])

    if max_side >= 18.0 or shipping_wt >= 20:
        # Large Bulky tier (e.g., AG-LUM-004, AG-CER-012)
        unit_fee = 9.61 + max(0, shipping_wt - 1) * 0.38
    else:
        # Large Standard tier (e.g., Textiles, Decor)
        unit_fee = 5.40 + max(0, shipping_wt - 2) * 0.42

    return round(unit_fee * qty, 2)


def assign_amazon_settlement_id(eligible_payout_ts: datetime) -> int:
    """Map an eligible DD+7 payout timestamp to its bi-weekly Amazon disbursement cycle."""
    for s_id, cycle_end in AMAZON_SETTLEMENT_CYCLES:
        if eligible_payout_ts <= cycle_end:
            return s_id
    return AMAZON_SETTLEMENT_CYCLES[-1][0]


def make_amazon_event_id(
    settlement_id: int,
    posted_dt: datetime,
    amazon_order_id: str,
    sku: str,
    amount_desc: str,
) -> str:
    """Canonical MD5 primary key per Warehouse Architecture specification."""
    raw_key = f"{settlement_id}|{posted_dt.isoformat()}|{amazon_order_id}|{sku}|{amount_desc}"
    return hashlib.md5(raw_key.encode("utf-8")).hexdigest()


# =============================================================================
# 4. GENERATE SHOPIFY DTC, 3PL & ERP TABLES (SEED 42 — UNCHANGED)
# =============================================================================
def generate_dtc_and_erp_tables() -> dict[str, pd.DataFrame]:
    """Generate the 7 core DTC, 3PL, and ERP tables with deterministic logic traps."""
    rng = np.random.default_rng(SEED)

    df_cogs = build_erp_cogs_history()

    customer_pool = np.arange(100_001, 132_001, dtype=np.int64)

    month_choices = rng.choice([7, 8, 9], size=BASELINE_ORDERS, p=[0.31, 0.32, 0.37])
    month_bounds = {
        7: (datetime(2026, 7, 1, tzinfo=timezone.utc), 31 * 86400 - 1),
        8: (datetime(2026, 8, 1, tzinfo=timezone.utc), 31 * 86400 - 1),
        9: (datetime(2026, 9, 1, tzinfo=timezone.utc), 30 * 86400 - 1),
    }

    gateways = rng.choice(
        ["shopify_payments", "affirm", "klarna"],
        size=BASELINE_ORDERS,
        p=[0.62, 0.22, 0.16],
    )

    state_indices = rng.choice(len(US_STATES), size=BASELINE_ORDERS, p=STATE_WEIGHTS)
    zip_suffixes = rng.integers(100, 999, size=BASELINE_ORDERS)
    line_counts = rng.choice([1, 2, 3], size=BASELINE_ORDERS, p=[0.58, 0.30, 0.12])

    orders_rows: list[dict[str, Any]] = []
    lines_rows: list[dict[str, Any]] = []
    txns_rows: list[dict[str, Any]] = []
    refunds_rows: list[dict[str, Any]] = []
    line_refunds_rows: list[dict[str, Any]] = []
    shipments_rows: list[dict[str, Any]] = []

    order_line_id = 1_000_001
    transaction_id = 5_000_001
    refund_id = 8_000_001
    order_line_refund_id = 9_000_001

    # -------------------------------------------------------------------------
    # GENERATE BASELINE DTC ORDERS (test = False)
    # -------------------------------------------------------------------------
    for idx in range(BASELINE_ORDERS):
        order_id = 100_001 + idx
        customer_id = int(rng.choice(customer_pool))

        m = int(month_choices[idx])
        m_start, m_secs = month_bounds[m]
        created_at = m_start + timedelta(seconds=int(rng.integers(0, m_secs)))
        updated_at = created_at + timedelta(minutes=int(rng.integers(1, 15)))

        state_code, region, _, tax_rate, zip_prefix, primary_zone, zone_from_ewr = US_STATES[
            int(state_indices[idx])
        ]
        dest_zip = f"{zip_prefix}{int(zip_suffixes[idx]):03d}"

        n_lines = int(line_counts[idx])
        chosen_skus = rng.choice(SKUS, size=n_lines, replace=False, p=SKU_PROBS)

        is_vip_promo = created_at >= VIP_PROMO_START
        line_props = json.dumps(
            {"is_vip_promo": bool(is_vip_promo), "promo_code": "VIP25" if is_vip_promo else None}
        )

        order_items: list[dict[str, Any]] = []
        subtotal_price = 0.0

        for sku in chosen_skus:
            item_meta = CATALOG_BY_SKU[str(sku)]
            qty = 2 if (item_meta["category"] == "Decor" and rng.random() < 0.22) else 1
            price = item_meta["retail_price"]
            line_gross = round(price * qty, 2)
            subtotal_price = round(subtotal_price + line_gross, 2)

            line_rec = {
                "order_line_id": order_line_id,
                "order_id": order_id,
                "product_id": item_meta["product_id"],
                "variant_id": item_meta["variant_id"],
                "sku": str(sku),
                "quantity": qty,
                "price": price,
                "total_discount": 0.00,  # Trap 2: Always 0.00 at line level
                "properties": line_props,
            }
            lines_rows.append(line_rec)
            order_items.append(line_rec)
            order_line_id += 1

        # Trap 2: Header-level 25% VIP site-wide discount in September
        total_discounts = round(subtotal_price * VIP_DISCOUNT_RATE, 2) if is_vip_promo else 0.00
        net_merchandise = round(subtotal_price - total_discounts, 2)
        total_tax = round(net_merchandise * tax_rate, 2)
        total_shipping = 0.00 if net_merchandise >= FREE_SHIPPING_THRESHOLD else STANDARD_SHIPPING_FEE
        total_price = round(net_merchandise + total_tax + total_shipping, 2)

        # Refunds & Damaged Scrap Write-offs (Traps 4A & 4B)
        refunded_lines: list[tuple[dict[str, Any], int, str]] = []
        for l_rec in order_items:
            meta = CATALOG_BY_SKU[l_rec["sku"]]
            if rng.random() < meta["return_rate"]:
                r_qty = l_rec["quantity"]
                restock_type = "no_restock" if rng.random() < meta["scrap_rate"] else "return"
                refunded_lines.append((l_rec, r_qty, restock_type))

        if not refunded_lines:
            financial_status = "paid"
        elif len(refunded_lines) == len(order_items):
            financial_status = "refunded"
        else:
            financial_status = "partially_refunded"

        orders_rows.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "created_at": created_at,
                "updated_at": updated_at,
                "financial_status": financial_status,
                "subtotal_price": subtotal_price,
                "total_discounts": total_discounts,
                "total_tax": total_tax,
                "total_shipping": total_shipping,
                "total_price": total_price,
                "shipping_address_state": state_code,
                "shipping_address_zip": dest_zip,
                "test": False,
            }
        )

        # Payment Gateway Transaction (Trap 3: BNPL High-Fee Drag)
        gw = str(gateways[idx])
        if gw == "shopify_payments":
            fee = round(total_price * 0.029 + 0.30, 2)
        elif gw == "affirm":
            fee = round(total_price * 0.0599 + 0.30, 2)
        else:
            fee = round(total_price * 0.0649 + 0.30, 2)

        sale_txn_id = transaction_id
        txns_rows.append(
            {
                "transaction_id": sale_txn_id,
                "order_id": order_id,
                "parent_id": None,
                "gateway": gw,
                "kind": "sale",
                "status": "success",
                "amount": total_price,
                "fee": fee,
            }
        )
        transaction_id += 1

        if refunded_lines:
            lag_days = int(rng.integers(14, 31))
            refund_date = created_at + timedelta(days=lag_days, hours=int(rng.integers(1, 23)))

            refunds_rows.append(
                {
                    "refund_id": refund_id,
                    "order_id": order_id,
                    "refund_date": refund_date,
                }
            )

            refund_total_amount = 0.0
            for l_rec, r_qty, restock_type in refunded_lines:
                line_refund_sub = round(l_rec["price"] * r_qty, 2)
                net_refund_cash = (
                    round(line_refund_sub * (1.0 - VIP_DISCOUNT_RATE), 2)
                    if is_vip_promo
                    else line_refund_sub
                )
                refund_total_amount = round(refund_total_amount + net_refund_cash, 2)

                line_refunds_rows.append(
                    {
                        "order_line_refund_id": order_line_refund_id,
                        "refund_id": refund_id,
                        "order_line_id": l_rec["order_line_id"],
                        "quantity": r_qty,
                        "subtotal": line_refund_sub,
                        "restock_type": restock_type,
                    }
                )
                order_line_refund_id += 1

            txns_rows.append(
                {
                    "transaction_id": transaction_id,
                    "order_id": order_id,
                    "parent_id": sale_txn_id,
                    "gateway": gw,
                    "kind": "refund",
                    "status": "success",
                    "amount": refund_total_amount,
                    "fee": 0.00,
                }
            )
            transaction_id += 1
            refund_id += 1

        # 3PL Fulfillment & Parcel Routing (Trap 5: CA Stockout & Split-Ship)
        if region == "WEST":
            if created_at < CA_STOCKOUT_START:
                shipments_rows.append(
                    build_shipment_record(
                        f"SHIP-{order_id}-A", order_id, "ONT1_CA", dest_zip,
                        primary_zone, order_items, created_at, rng,
                    )
                )
            else:
                stockout_items = [i for i in order_items if i["sku"] in CA_STOCKOUT_SKUS]
                instock_items = [i for i in order_items if i["sku"] not in CA_STOCKOUT_SKUS]

                if stockout_items and instock_items:
                    shipments_rows.append(
                        build_shipment_record(
                            f"SHIP-{order_id}-A", order_id, "ONT1_CA", dest_zip,
                            primary_zone, instock_items, created_at, rng,
                        )
                    )
                    shipments_rows.append(
                        build_shipment_record(
                            f"SHIP-{order_id}-B", order_id, "EWR1_NJ", dest_zip,
                            zone_from_ewr, stockout_items, created_at, rng,
                        )
                    )
                elif stockout_items:
                    shipments_rows.append(
                        build_shipment_record(
                            f"SHIP-{order_id}-A", order_id, "EWR1_NJ", dest_zip,
                            zone_from_ewr, stockout_items, created_at, rng,
                        )
                    )
                else:
                    shipments_rows.append(
                        build_shipment_record(
                            f"SHIP-{order_id}-A", order_id, "ONT1_CA", dest_zip,
                            primary_zone, instock_items, created_at, rng,
                        )
                    )
        elif region == "EAST":
            shipments_rows.append(
                build_shipment_record(
                    f"SHIP-{order_id}-A", order_id, "EWR1_NJ", dest_zip,
                    primary_zone, order_items, created_at, rng,
                )
            )
        else:
            shipments_rows.append(
                build_shipment_record(
                    f"SHIP-{order_id}-A", order_id, "EWR1_NJ", dest_zip,
                    zone_from_ewr, order_items, created_at, rng,
                )
            )

    # Logic Trap 1B: Inject 85 Internal QA Test Orders
    for t_idx in range(QA_TEST_ORDER_COUNT):
        test_order_id = 900_001 + t_idx
        created_at = Q3_START + timedelta(seconds=int(rng.integers(0, Q3_TOTAL_SECONDS)))
        updated_at = created_at + timedelta(minutes=2)
        sku = str(rng.choice(SKUS))
        meta = CATALOG_BY_SKU[sku]
        qty = int(rng.integers(1, 4))
        sub = round(meta["retail_price"] * qty, 2)
        tax = round(sub * 0.0825, 2)
        ship = 0.00 if sub >= FREE_SHIPPING_THRESHOLD else STANDARD_SHIPPING_FEE
        tot = round(sub + tax + ship, 2)

        orders_rows.append(
            {
                "order_id": test_order_id,
                "customer_id": 999,
                "created_at": created_at,
                "updated_at": updated_at,
                "financial_status": "paid",
                "subtotal_price": sub,
                "total_discounts": 0.00,
                "total_tax": tax,
                "total_shipping": ship,
                "total_price": tot,
                "shipping_address_state": "CA",
                "shipping_address_zip": "90210",
                "test": True,
            }
        )
        lines_rows.append(
            {
                "order_line_id": order_line_id,
                "order_id": test_order_id,
                "product_id": meta["product_id"],
                "variant_id": meta["variant_id"],
                "sku": sku,
                "quantity": qty,
                "price": meta["retail_price"],
                "total_discount": 0.00,
                "properties": json.dumps({"is_vip_promo": False, "qa_test": True}),
            }
        )
        order_line_id += 1

        txns_rows.append(
            {
                "transaction_id": transaction_id,
                "order_id": test_order_id,
                "parent_id": None,
                "gateway": "bogus",
                "kind": "sale",
                "status": "success",
                "amount": tot,
                "fee": 0.00,
            }
        )
        transaction_id += 1

    # Logic Trap 1A: Inject 420 At-Least-Once Webhook Duplicate Retries
    dup_indices = rng.choice(BASELINE_ORDERS, size=WEBHOOK_DUPLICATE_COUNT, replace=False)
    for d_idx in dup_indices:
        orig = orders_rows[int(d_idx)].copy()
        retry_delay_mins = int(rng.integers(5, 46))
        orig["updated_at"] = orig["updated_at"] + timedelta(minutes=retry_delay_mins)
        orders_rows.append(orig)

    df_orders = pd.DataFrame(orders_rows)
    df_lines = pd.DataFrame(lines_rows)
    df_txns = pd.DataFrame(txns_rows)
    df_txns["parent_id"] = df_txns["parent_id"].astype("Int64")
    df_refunds = pd.DataFrame(refunds_rows)
    df_line_refunds = pd.DataFrame(line_refunds_rows)
    df_shipments = pd.DataFrame(shipments_rows)

    return {
        "raw_erp_product_landed_cogs_history": df_cogs,
        "raw_shopify_orders": df_orders,
        "raw_shopify_order_lines": df_lines,
        "raw_shopify_transactions": df_txns,
        "raw_shopify_refunds": df_refunds,
        "raw_shopify_order_line_refunds": df_line_refunds,
        "raw_3pl_shipments": df_shipments,
    }


# =============================================================================
# 5. GENERATE AMAZON SELLER CENTRAL (FBA 3P) TABLES (ISOLATED RNG STREAM)
# =============================================================================
def generate_amazon_fba_tables() -> dict[str, pd.DataFrame]:
    """
    Generate append-only Amazon SP-API Financial Events & Channel Service Fees:
      1. raw_amazon_settlement_events (Order & Refund ledger rows with DD+7 payout lag)
      2. raw_amazon_financial_service_fees (Account-level storage/inbound overhead)
    Uses an independent RNG stream (SEED + 100) so DTC/3PL/ERP tables remain untouched.
    """
    amz_rng = np.random.default_rng(SEED + 100)

    month_choices = amz_rng.choice([7, 8, 9], size=AMAZON_FBA_ORDERS, p=[0.32, 0.34, 0.34])
    month_bounds = {
        7: (datetime(2026, 7, 1, tzinfo=timezone.utc), 31 * 86400 - 1),
        8: (datetime(2026, 8, 1, tzinfo=timezone.utc), 31 * 86400 - 1),
        9: (datetime(2026, 9, 1, tzinfo=timezone.utc), 30 * 86400 - 1),
    }

    # Amazon 3P baskets skew heavily toward single-unit orders (82% 1-line, 18% 2-line)
    line_counts = amz_rng.choice([1, 2], size=AMAZON_FBA_ORDERS, p=[0.82, 0.18])

    events_rows: list[dict[str, Any]] = []
    service_fee_rows: list[dict[str, Any]] = []

    for idx in range(AMAZON_FBA_ORDERS):
        # Standard US Amazon 3P Order ID format (e.g., 112-1000001-4829103)
        amz_order_id = (
            f"11{1 + (idx % 4)}-{1_000_001 + idx:07d}-"
            f"{int(amz_rng.integers(1_000_000, 9_999_999)):07d}"
        )

        m = int(month_choices[idx])
        m_start, m_secs = month_bounds[m]
        order_ts = m_start + timedelta(seconds=int(amz_rng.integers(0, m_secs)))

        # Posted to financial ledger upon FBA shipment (12–36 hours post checkout)
        posted_ts = order_ts + timedelta(hours=int(amz_rng.integers(12, 37)))

        # DD+7 Reserve Policy: delivery (2-4d) + 7-day hold -> bi-weekly settlement cycle
        delivery_days = int(amz_rng.integers(2, 5))
        eligible_payout_ts = order_ts + timedelta(days=delivery_days + 7)
        settlement_id = assign_amazon_settlement_id(eligible_payout_ts)

        n_lines = int(line_counts[idx])
        chosen_skus = amz_rng.choice(SKUS, size=n_lines, replace=False, p=SKU_PROBS)
        has_coupon = bool(amz_rng.random() < AMAZON_COUPON_PROMO_RATE)

        for sku_raw in chosen_skus:
            sku = str(sku_raw)
            meta = CATALOG_BY_SKU[sku]
            qty = 2 if (meta["category"] == "Decor" and amz_rng.random() < 0.15) else 1

            principal = round(meta["retail_price"] * qty, 2)
            promo_discount = (
                round(principal * AMAZON_COUPON_DISCOUNT_PCT, 2) if has_coupon else 0.00
            )
            net_item_price = round(principal - promo_discount, 2)
            commission_fee = round(net_item_price * AMAZON_REFERRAL_FEE_RATE, 2)
            fba_fee = compute_fba_weight_based_fee(meta, qty)

            # 1) ItemPrice -> Principal (+ credit)
            events_rows.append(
                {
                    "event_id": make_amazon_event_id(
                        settlement_id, posted_ts, amz_order_id, sku, "Principal"
                    ),
                    "settlement_id": settlement_id,
                    "amazon_order_id": amz_order_id,
                    "posted_date_time": posted_ts,
                    "transaction_type": "Order",
                    "amount_type": "ItemPrice",
                    "amount_description": "Principal",
                    "sku": sku,
                    "quantity": qty,
                    "amount": principal,
                }
            )

            # 2) Promotion -> CouponDiscount (- deduction, when applicable)
            if promo_discount > 0:
                events_rows.append(
                    {
                        "event_id": make_amazon_event_id(
                            settlement_id, posted_ts, amz_order_id, sku, "CouponDiscount"
                        ),
                        "settlement_id": settlement_id,
                        "amazon_order_id": amz_order_id,
                        "posted_date_time": posted_ts,
                        "transaction_type": "Order",
                        "amount_type": "Promotion",
                        "amount_description": "CouponDiscount",
                        "sku": sku,
                        "quantity": qty,
                        "amount": -promo_discount,
                    }
                )

            # 3) ItemFees -> Commission (-15% referral fee)
            events_rows.append(
                {
                    "event_id": make_amazon_event_id(
                        settlement_id, posted_ts, amz_order_id, sku, "Commission"
                    ),
                    "settlement_id": settlement_id,
                    "amazon_order_id": amz_order_id,
                    "posted_date_time": posted_ts,
                    "transaction_type": "Order",
                    "amount_type": "ItemFees",
                    "amount_description": "Commission",
                    "sku": sku,
                    "quantity": qty,
                    "amount": -commission_fee,
                }
            )

            # 4) ItemFees -> FBAWeightBasedFee (- fulfillment fee)
            events_rows.append(
                {
                    "event_id": make_amazon_event_id(
                        settlement_id, posted_ts, amz_order_id, sku, "FBAWeightBasedFee"
                    ),
                    "settlement_id": settlement_id,
                    "amazon_order_id": amz_order_id,
                    "posted_date_time": posted_ts,
                    "transaction_type": "Order",
                    "amount_type": "ItemFees",
                    "amount_description": "FBAWeightBasedFee",
                    "sku": sku,
                    "quantity": qty,
                    "amount": -fba_fee,
                }
            )

            # 5) Amazon FBA Refunds (14-30d lag; FBA outbound fee is non-refundable;
            #    Amazon credits back referral fee minus Refund Admin Fee = min(20%, $5.00))
            if amz_rng.random() < meta["return_rate"]:
                refund_lag_days = int(amz_rng.integers(14, 31))
                refund_posted_ts = posted_ts + timedelta(
                    days=refund_lag_days, hours=int(amz_rng.integers(1, 23))
                )
                refund_settlement_id = assign_amazon_settlement_id(refund_posted_ts)

                # Refunded Principal (- deduction)
                events_rows.append(
                    {
                        "event_id": make_amazon_event_id(
                            refund_settlement_id, refund_posted_ts, amz_order_id, sku, "Principal"
                        ),
                        "settlement_id": refund_settlement_id,
                        "amazon_order_id": amz_order_id,
                        "posted_date_time": refund_posted_ts,
                        "transaction_type": "Refund",
                        "amount_type": "ItemPrice",
                        "amount_description": "Principal",
                        "sku": sku,
                        "quantity": qty,
                        "amount": -net_item_price,
                    }
                )

                # Partial Commission Credit (+ credit, net of Amazon Refund Admin Fee)
                refund_admin_fee = min(round(commission_fee * 0.20, 2), 5.00)
                commission_credit = round(commission_fee - refund_admin_fee, 2)
                events_rows.append(
                    {
                        "event_id": make_amazon_event_id(
                            refund_settlement_id, refund_posted_ts, amz_order_id, sku, "Commission"
                        ),
                        "settlement_id": refund_settlement_id,
                        "amazon_order_id": amz_order_id,
                        "posted_date_time": refund_posted_ts,
                        "transaction_type": "Refund",
                        "amount_type": "ItemFees",
                        "amount_description": "Commission",
                        "sku": sku,
                        "quantity": qty,
                        "amount": commission_credit,
                    }
                )

    # -------------------------------------------------------------------------
    # CHANNEL-LEVEL OVERHEAD: raw_amazon_financial_service_fees (Q3 Cycles)
    # -------------------------------------------------------------------------
    q3_overhead_schedule = [
        # (settlement_id, posted_date, fee_type, amount_usd)
        (20260714, "2026-07-08", "FBAInventoryStorageFee",  -4820.50),
        (20260714, "2026-07-11", "InboundPlacementFee",     -2640.00),
        (20260728, "2026-07-22", "LowInventoryLevelFee",     -915.40),
        (20260811, "2026-08-07", "FBAInventoryStorageFee",  -5190.25),
        (20260811, "2026-08-10", "InboundPlacementFee",     -3180.00),
        (20260825, "2026-08-18", "AgedInventorySurcharge",   -740.80),
        (20260825, "2026-08-23", "LowInventoryLevelFee",    -1285.60),
        (20260908, "2026-09-07", "FBAInventoryStorageFee",  -5410.75),
        (20260908, "2026-09-08", "InboundPlacementFee",     -3420.00),
        (20260922, "2026-09-16", "AgedInventorySurcharge",   -890.00),
        (20260922, "2026-09-21", "LowInventoryLevelFee",    -1495.20),
        (20261006, "2026-09-30", "FBAInventoryStorageFee",  -5650.00),
    ]

    for seq, (s_id, p_date, f_type, amt) in enumerate(q3_overhead_schedule, start=1):
        service_fee_rows.append(
            {
                "service_fee_id": f"AMZ-SFEE-{s_id}-{seq:03d}",
                "settlement_id": s_id,
                "fee_type": f_type,
                "posted_date": p_date,
                "amount": amt,
            }
        )

    return {
        "raw_amazon_settlement_events": pd.DataFrame(events_rows),
        "raw_amazon_financial_service_fees": pd.DataFrame(service_fee_rows),
    }


# =============================================================================
# 6. EXPORT PARQUET ONLY VIA DUCKDB
# =============================================================================
def export_parquet_tables_via_duckdb(tables: dict[str, pd.DataFrame]) -> None:
    """Enforce exact SQL schemas and export Snappy-compressed Parquet files only."""
    con = duckdb.connect(database=":memory:")

    schema_queries = {
        "raw_erp_product_landed_cogs_history": """
            SELECT
                CAST(cogs_id AS BIGINT) AS cogs_id,
                CAST(sku AS VARCHAR) AS sku,
                CAST(unit_mfg_cost AS DECIMAL(12,2)) AS unit_mfg_cost,
                CAST(unit_ocean_freight AS DECIMAL(12,2)) AS unit_ocean_freight,
                CAST(unit_customs_tariff AS DECIMAL(12,2)) AS unit_customs_tariff,
                CAST(landed_unit_cost AS DECIMAL(12,2)) AS landed_unit_cost,
                CAST(effective_start_date AS DATE) AS effective_start_date,
                CAST(effective_end_date AS DATE) AS effective_end_date,
                CAST(is_current AS BOOLEAN) AS is_current
            FROM df_input
        """,
        "raw_shopify_orders": """
            SELECT
                CAST(order_id AS BIGINT) AS order_id,
                CAST(customer_id AS BIGINT) AS customer_id,
                CAST(created_at AS TIMESTAMPTZ) AS created_at,
                CAST(updated_at AS TIMESTAMPTZ) AS updated_at,
                CAST(financial_status AS VARCHAR) AS financial_status,
                CAST(subtotal_price AS DECIMAL(12,2)) AS subtotal_price,
                CAST(total_discounts AS DECIMAL(12,2)) AS total_discounts,
                CAST(total_tax AS DECIMAL(12,2)) AS total_tax,
                CAST(total_shipping AS DECIMAL(12,2)) AS total_shipping,
                CAST(total_price AS DECIMAL(12,2)) AS total_price,
                CAST(shipping_address_state AS VARCHAR) AS shipping_address_state,
                CAST(shipping_address_zip AS VARCHAR) AS shipping_address_zip,
                CAST(test AS BOOLEAN) AS test
            FROM df_input
        """,
        "raw_shopify_order_lines": """
            SELECT
                CAST(order_line_id AS BIGINT) AS order_line_id,
                CAST(order_id AS BIGINT) AS order_id,
                CAST(product_id AS BIGINT) AS product_id,
                CAST(variant_id AS BIGINT) AS variant_id,
                CAST(sku AS VARCHAR) AS sku,
                CAST(quantity AS INTEGER) AS quantity,
                CAST(price AS DECIMAL(12,2)) AS price,
                CAST(total_discount AS DECIMAL(12,2)) AS total_discount,
                CAST(properties AS JSON) AS properties
            FROM df_input
        """,
        "raw_shopify_transactions": """
            SELECT
                CAST(transaction_id AS BIGINT) AS transaction_id,
                CAST(order_id AS BIGINT) AS order_id,
                CAST(parent_id AS BIGINT) AS parent_id,
                CAST(gateway AS VARCHAR) AS gateway,
                CAST(kind AS VARCHAR) AS kind,
                CAST(status AS VARCHAR) AS status,
                CAST(amount AS DECIMAL(12,2)) AS amount,
                CAST(fee AS DECIMAL(12,2)) AS fee
            FROM df_input
        """,
        "raw_shopify_refunds": """
            SELECT
                CAST(refund_id AS BIGINT) AS refund_id,
                CAST(order_id AS BIGINT) AS order_id,
                CAST(refund_date AS TIMESTAMPTZ) AS refund_date
            FROM df_input
        """,
        "raw_shopify_order_line_refunds": """
            SELECT
                CAST(order_line_refund_id AS BIGINT) AS order_line_refund_id,
                CAST(refund_id AS BIGINT) AS refund_id,
                CAST(order_line_id AS BIGINT) AS order_line_id,
                CAST(quantity AS INTEGER) AS quantity,
                CAST(subtotal AS DECIMAL(12,2)) AS subtotal,
                CAST(restock_type AS VARCHAR) AS restock_type
            FROM df_input
        """,
        "raw_3pl_shipments": """
            SELECT
                CAST(shipment_id AS VARCHAR) AS shipment_id,
                CAST(order_id AS BIGINT) AS order_id,
                CAST(origin_warehouse_code AS VARCHAR) AS origin_warehouse_code,
                CAST(destination_postal_code AS VARCHAR) AS destination_postal_code,
                CAST(carrier_service_tier AS VARCHAR) AS carrier_service_tier,
                CAST(actual_scale_weight_lbs AS DECIMAL(10,2)) AS actual_scale_weight_lbs,
                CAST(package_length_in AS DECIMAL(10,2)) AS package_length_in,
                CAST(package_width_in AS DECIMAL(10,2)) AS package_width_in,
                CAST(package_height_in AS DECIMAL(10,2)) AS package_height_in,
                CAST(dimensional_weight_lbs AS DECIMAL(10,2)) AS dimensional_weight_lbs,
                CAST(billed_zone AS INTEGER) AS billed_zone,
                CAST(base_freight_charge AS DECIMAL(12,2)) AS base_freight_charge,
                CAST(fuel_surcharge AS DECIMAL(12,2)) AS fuel_surcharge,
                CAST(residential_surcharge AS DECIMAL(12,2)) AS residential_surcharge,
                CAST(peak_surcharge AS DECIMAL(12,2)) AS peak_surcharge,
                CAST(pick_pack_fee AS DECIMAL(12,2)) AS pick_pack_fee,
                CAST(shipped_at AS TIMESTAMPTZ) AS shipped_at
            FROM df_input
        """,
        "raw_amazon_settlement_events": """
            SELECT
                CAST(event_id AS VARCHAR) AS event_id,
                CAST(settlement_id AS BIGINT) AS settlement_id,
                CAST(amazon_order_id AS VARCHAR) AS amazon_order_id,
                CAST(posted_date_time AS TIMESTAMPTZ) AS posted_date_time,
                CAST(transaction_type AS VARCHAR) AS transaction_type,
                CAST(amount_type AS VARCHAR) AS amount_type,
                CAST(amount_description AS VARCHAR) AS amount_description,
                CAST(sku AS VARCHAR) AS sku,
                CAST(quantity AS INTEGER) AS quantity,
                CAST(amount AS DECIMAL(12,2)) AS amount
            FROM df_input
        """,
        "raw_amazon_financial_service_fees": """
            SELECT
                CAST(service_fee_id AS VARCHAR) AS service_fee_id,
                CAST(settlement_id AS BIGINT) AS settlement_id,
                CAST(fee_type AS VARCHAR) AS fee_type,
                CAST(posted_date AS DATE) AS posted_date,
                CAST(amount AS DECIMAL(12,2)) AS amount
            FROM df_input
        """,
    }

    for table_name, df in tables.items():
        con.register("df_input", df)
        parquet_path = OUTPUT_DIR / f"{table_name}.parquet"
        select_sql = schema_queries[table_name]

        con.execute(
            f"COPY ({select_sql}) TO '{parquet_path.as_posix()}' (FORMAT PARQUET, COMPRESSION SNAPPY)"
        )
        con.unregister("df_input")

    con.close()


# =============================================================================
# 7. END-OF-RUN AUDIT SUMMARY
# =============================================================================
def print_audit_report(tables: dict[str, pd.DataFrame]) -> None:
    """Print comprehensive validation & logic-trap audit summary across all 9 tables."""
    df_orders = tables["raw_shopify_orders"]
    df_lines = tables["raw_shopify_order_lines"]
    df_txns = tables["raw_shopify_transactions"]
    df_line_refunds = tables["raw_shopify_order_line_refunds"]
    df_shipments = tables["raw_3pl_shipments"]
    df_amz_events = tables["raw_amazon_settlement_events"]
    df_amz_fees = tables["raw_amazon_financial_service_fees"]

    # DTC & 3PL Audit Metrics
    dup_order_rows = len(df_orders) - df_orders["order_id"].nunique()
    qa_test_orders = int(df_orders[df_orders["test"] == True]["order_id"].nunique())

    ship_counts = df_shipments.groupby("order_id")["shipment_id"].count()
    split_order_ids = ship_counts[ship_counts > 1].index
    split_packages = int(df_shipments[df_shipments["order_id"].isin(split_order_ids)].shape[0])
    zone_7_8_count = int(df_shipments[df_shipments["billed_zone"].isin([7, 8])].shape[0])

    no_restock_total = int((df_line_refunds["restock_type"] == "no_restock").sum())
    ceramics_line_ids = set(df_lines[df_lines["sku"] == "AG-CER-012"]["order_line_id"])
    ceramics_no_restock = int(
        df_line_refunds[
            (df_line_refunds["order_line_id"].isin(ceramics_line_ids))
            & (df_line_refunds["restock_type"] == "no_restock")
        ].shape[0]
    )

    # Amazon FBA Audit Metrics
    amz_unique_events = df_amz_events["event_id"].nunique()
    amz_distinct_orders = df_amz_events["amazon_order_id"].nunique()
    amz_refund_orders = df_amz_events[df_amz_events["transaction_type"] == "Refund"][
        "amazon_order_id"
    ].nunique()
    amz_principal = df_amz_events[
        (df_amz_events["transaction_type"] == "Order")
        & (df_amz_events["amount_description"] == "Principal")
    ]["amount"].sum()
    amz_commission = df_amz_events[df_amz_events["amount_description"] == "Commission"][
        "amount"
    ].sum()
    amz_fba_fees = df_amz_events[df_amz_events["amount_description"] == "FBAWeightBasedFee"][
        "amount"
    ].sum()
    amz_overhead = df_amz_fees["amount"].sum()

    print("\n" + "=" * 80)
    print("AETHER GOODS — OMNICHANNEL SYNTHETIC DATA AUDIT SUMMARY (Q3 2026)")
    print("=" * 80)

    print("\n1. EXACT TABLE ROW COUNTS (9 TABLES)")
    for name, df in tables.items():
        print(f"   - {name:<40}: {len(df):>10,} rows")

    print("\n2. DISTINCT ORDER_ID RECONCILIATION (SHOPIFY DTC & 3PL)")
    print(f"   - raw_shopify_orders                    : {df_orders['order_id'].nunique():>10,} distinct order_ids")
    print(f"   - raw_shopify_order_lines               : {df_lines['order_id'].nunique():>10,} distinct order_ids")
    print(f"   - raw_shopify_transactions              : {df_txns['order_id'].nunique():>10,} distinct order_ids")
    print(f"   - raw_3pl_shipments (excl. QA tests)    : {df_shipments['order_id'].nunique():>10,} distinct order_ids")

    print("\n3. INJECTED PIPELINE ANOMALIES (DTC TRAPS 1A, 1B, 4B, 5)")
    print(f"   - Webhook duplicate rows (Trap 1A)      : {dup_order_rows:>10,} (target: {WEBHOOK_DUPLICATE_COUNT})")
    print(f"   - Internal QA test orders (Trap 1B)     : {qa_test_orders:>10,} (target: {QA_TEST_ORDER_COUNT})")
    print(f"   - Split-shipment orders (Trap 5)        : {len(split_order_ids):>10,} orders ({split_packages:,} pkgs)")
    print(f"   - Zone 7/8 long-haul shipments          : {zone_7_8_count:>10,} packages")
    print(f"   - Total 'no_restock' return lines       : {no_restock_total:>10,} lines")
    print(f"   - Fragile Ceramics (AG-CER-012) scrap   : {ceramics_no_restock:>10,} lines")

    print("\n4. AMAZON SELLER CENTRAL (FBA 3P) RECONCILIATION")
    print(f"   - Distinct amazon_order_id              : {amz_distinct_orders:>10,} (target: {AMAZON_FBA_ORDERS:,})")
    print(f"   - Unique event_id PK check              : {amz_unique_events:>10,} / {len(df_amz_events):,} rows")
    print(f"   - Orders with Refund events             : {amz_refund_orders:>10,} orders")
    print(f"   - Gross Principal Sales (Order)         : ${amz_principal:>13,.2f}")
    print(f"   - Net Referral Commissions              : ${amz_commission:>13,.2f}")
    print(f"   - Outbound FBA Weight-Based Fees        : ${amz_fba_fees:>13,.2f}")
    print(f"   - Channel Overhead (Service Fees)       : ${amz_overhead:>13,.2f}")

    print("\n5. OUTPUT PARQUET FILE VERIFICATION (./data/raw/)")
    all_ok = amz_unique_events == len(df_amz_events)
    for name in tables:
        fpath = OUTPUT_DIR / f"{name}.parquet"
        exists = fpath.exists()
        size_kb = (fpath.stat().st_size / 1024.0) if exists else 0.0
        status = "OK" if (exists and size_kb > 0) else "MISSING/EMPTY"
        if status != "OK":
            all_ok = False
        print(f"   - {fpath.name:<48} | {size_kb:>9.1f} KB | {status}")

    print("\n" + "=" * 80)
    print(f"VALIDATION STATUS: {'ALL CHECKS PASSED' if all_ok else 'FAILED'}")
    print("=" * 80 + "\n")


def main() -> None:
    dtc_tables = generate_dtc_and_erp_tables()
    amz_tables = generate_amazon_fba_tables()
    all_tables = {**dtc_tables, **amz_tables}

    export_parquet_tables_via_duckdb(all_tables)
    print_audit_report(all_tables)


if __name__ == "__main__":
    main()