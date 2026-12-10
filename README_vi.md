<div align="center">
  <img src="assets/logo_aether_goods.png" alt="Logo Aether Goods" width="140" />
  <h1>Aether Goods — Hệ Thống Phân Tích P&amp;L &amp; Chẩn Đoán Biên Lợi Nhuận E-Commerce Đa Kênh</h1>
  <p>
    <strong>Báo Cáo P&amp;L Quản Trị 5 Tầng, Mô Hình Direct Lake (TMDL) &amp; Kinh Tế Học Đơn Vị (Unit Economics)</strong>
  </p>
  <p>
    <a href="README.md">English</a> · <a href="README.vi.md"><strong>Tiếng Việt</strong></a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Microsoft%20Fabric-Ho%C3%A0n%20Th%C3%A0nh-0078D4?style=flat-square&logo=microsoft" alt="Microsoft Fabric" />
    <img src="https://img.shields.io/badge/Power%20BI-Direct%20Lake%20%7C%20TMDL%20%7C%20PBIR-F2C811?style=flat-square&logo=powerbi&logoColor=black" alt="Power BI" />
    <img src="https://img.shields.io/badge/GCP%20%7C%20BigQuery%20%7C%20Dataform-%C4%90ang%20Tri%E1%BB%83n%20Khai-4285F4?style=flat-square&logo=googlecloud" alt="GCP" />
    <img src="https://img.shields.io/badge/Sai%20L%E1%BB%87ch%20%C4%90%E1%BB%91i%20So%C3%A1t-%240.00-2EA043?style=flat-square" alt="Zero Variance" />
  </p>
</div>

---

## 1. Bối Cảnh Kinh Doanh & Bài Toán Phân Tích

**Aether Goods** là thương hiệu thương mại điện tử ngành hàng *Home Goods & Decor* tại Mỹ (quy mô ~$25 triệu GMV/năm), vận hành đa kênh trên **Shopify Direct-to-Consumer (DTC)** và **Amazon 3P Seller Central (FBA)** cùng hệ thống kho vận 3PL hai bờ nước Mỹ (`ONT1_CA` tại California và `EWR1_NJ` tại New Jersey).

Việc chỉ theo dõi báo cáo thô từ sàn/website (Gross Sales, ROAS) che giấu 6 điểm rò rỉ dữ liệu và vận hành nghiêm trọng:
1. **Trùng lặp Webhook & Đơn hàng thử nghiệm:** Cơ chế *at-least-once delivery* gây trùng lặp đơn hàng và lẫn các giao dịch test (`gateway = 'bogus'`), làm phồng ảo doanh thu.
2. **Độ trễ Hoàn tiền & Hủy hàng hỏng (Scrap Write-Off):** Trả hàng chéo kỳ kế toán và các đơn hoàn không thể tái nhập kho (`no_restock`) phải ghi nhận mất trắng 100% Landed COGS vào tầng CM1.
3. **Lạm phát Giá vốn Nhập khẩu (SCD Type 2 COGS):** Chi phí sản xuất và cước tàu biển tăng đột biến (+18.4%) giữa quý, đòi hỏi join theo khoảng thời gian hiệu lực (*point-in-time*).
4. **Đứt hàng 3PL, Nhảy vùng (Zone Jumping) & Tách kiện (Split Shipments):** Kho bờ Tây (`ONT1_CA`) đứt hàng buộc điều chuyển đơn từ bờ Đông (`EWR1_NJ`) đi xuyên bang (Zone 7–8) và tách nhiều kiện hàng.
5. **Chi phí ẩn từ Cổng trả góp BNPL:** `Affirm` và `Klarna` thu phí 5.9%–6.5% + $0.30 tính trên tổng tiền checkout (gồm cả thuế & phí ship) thay vì mức 2.9% của thẻ tín dụng thông thường.
6. **Chuẩn hóa đa kênh (Shopify DTC vs. Amazon FBA):** Hợp nhất dữ liệu cấp đơn hàng của Shopify với sổ cái sự kiện giải ngân (SP-API Settlement Events) và các loại phí lưu kho/dịch vụ cấp tài khoản của Amazon FBA.

Dự án này xây dựng hoàn chỉnh hệ thống **P&L Quản trị 5 tầng** (`Gross Sales → Net Sales → CM1 → CM2 → CM3 → EBITDA`) đảm bảo **đối soát khớp tuyệt đối `$0.00`** giữa dữ liệu thô, kho dữ liệu SQL và báo cáo Power BI.

---

## 2. Kiến Trúc Hệ Thống End-to-End

```text
[9 Bảng Parquet Thô] (Shopify DTC, Amazon FBA, 3PL Shipments, ERP COGS)
        │
        ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    MICROSOFT FABRIC (Đã hoàn thành)                     │
│  Bronze (raw.*)      : 9 Bảng thô qua Copy Job / Lakehouse / Notebook   │
│  Silver (silver.*)   : 9 T-SQL Views (5 stg_* + 4 int_*)                │
│                        • Khử trùng lặp, SCD2 COGS, gom kiện 3PL         │
│  Gold (gold.*)       : Star Schema (7 Bảng) + usp_refresh_pnl_mart      │
│                        • fct_pnl_ledger & fct_orders_unit_economics     │
│  Semantic Model      : Direct Lake (sm_aether_goods_pnl, chuẩn TMDL)    │
│  BI Layer            : Báo cáo Power BI 3 trang (chuẩn PBIR)            │
└─────────────────────────────────────────────────────────────────────────┘
        │
        ▼  (Nhân bản đa đám mây — Giai đoạn tiếp theo)
┌─────────────────────────────────────────────────────────────────────────┐
│              GOOGLE CLOUD PLATFORM (Đang triển khai)                    │
│  GCS → BigQuery (Bronze) → Dataform (Silver/Gold) → Looker Studio       │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Kết Quả Đối Soát Tài Chính Q3 2026 (`Tất cả các kênh`)

Toàn bộ số liệu dưới đây đã được kiểm toán khớp **`$0.00`** giữa `wh_ecommerce` (T-SQL) và Power BI Direct Lake (`Is Q3? = True`):

| Tầng P&L | Thực tế Q3 2026 | % trên Net Sales | Tín hiệu chẩn đoán chính |
| :--- | :---: | :---: | :--- |
| **Gross Sales** | `$10,719,246` | `119.2%` | Doanh số niêm yết trước khuyến mãi & hoàn trả |
| **Net Sales** | **`$8,995,244`** | **`100.0%`** | Doanh thu thuần thực ghi nhận |
| **CM1 (Product Margin)** | **`$5,297,027`** | **`58.9%`** | Landed COGS tăng vọt từ `-32.1%` (Th7) → `-53.6%` (Th9) |
| **CM2 (Fulfillment Margin)** | **`$2,894,185`** | **`32.2%`** | Outbound Freight tăng từ `-11.5%` (Th7) → `-20.5%` (Th9) |
| **CM3 (Marketing Margin)** | **`$1,239,185`** | **`13.8%`** | Chuyển sang **âm trong Tháng 9 (`-$216,316`, `-8.0%`)** |
| **EBITDA** | **`$503,546.77`** | **`5.6%`** | Lợi nhuận hoạt động sau G&A (`$700K`) & phí tài khoản FBA |

### Các Chỉ Số Vận Hành & Marketing Trọng Yếu (Q3 2026)
* **Hiệu quả Marketing:** `POAS = 1.75x` (`CM2 / Ad Spend`), `Breakeven ROAS = 3.11x`, `Blended MER = 5.44x`.
* **Quy mô kênh Shopify DTC:** `44,500` đơn hàng hợp lệ | Chi phí Fulfillment trung bình/đơn: **`$36.04`**.
* **Đứt gãy kho vận 3PL (từ Tuần 31–32):** `Split Shipment % = 6.70%`, `Zone 7–8 Share % = 15.38%`. Các đơn tách 2 kho (`EWR1_NJ, ONT1_CA`) có chi phí fulfillment cao hơn gấp đôi đơn xuất từ `ONT1_CA` và kéo tụt biên CM2.
* **Tác động cổng trả góp BNPL:** `Affirm` & `Klarna` chiếm **`38.04%`** số đơn DTC, phát sinh mức phí thực tế **`7.65%–8.19%`** trên Net Sales (so với **`3.77%`** của `shopify_payments`), kéo biên CM2 kênh DTC giảm xuống **`24.84%–25.33%`** (so với **`29.43%`**).

---

## 4. Báo Cáo Quản Trị Power BI 3 Trang

1. **Trang 1 — Báo cáo P&L 5 tầng chuẩn kế toán:** Matrix P&L sử dụng bảng ngắt kết nối `gold.dim_pnl_template` kết hợp DAX `SWITCH()`, hiển thị số thực tế theo tháng, `% of Net Sales`, `Q3 Total`, và lọc động theo kênh bán.
2. **Trang 2 — Biểu đồ Thác nước (Waterfall) & Xu hướng Biên lợi nhuận:** Biểu đồ Waterfall từ Gross Sales → EBITDA (`row_type = 'DETAIL'`), bộ thẻ KPI `POAS / Breakeven ROAS / Blended MER`, đường xu hướng co hẹp biên lợi nhuận và biến động EBITDA theo kênh.
3. **Trang 3 — Chẩn đoán Chi phí Vận hành DTC:** Phân tích cấp đơn hàng (`Shopify DTC Only`) soi rõ hiệu quả từng kho (`ONT1_CA` vs. `EWR1_NJ` vs. tách đơn), cú sốc Zone 7–8 theo tuần và độ bào mòn biên lợi nhuận từ phí BNPL.

| Trang 1: Báo cáo P&L | Trang 2: Waterfall & Xu hướng | Trang 3: Vận hành DTC |
| :---: | :---: | :---: |
| ![Trang 1 P&L](assets/page1_pnl.png) | ![Trang 2 Waterfall](assets/page2_waterfall.png) | ![Trang 3 DTC Drivers](assets/page3_dtc_drivers.png) |

---

## 5. Cấu Trúc Thư Mục Repository

```text
us-ecom-analytics-aether-goods/
├── fabric/                                      # Thư mục đồng bộ Git của Microsoft Fabric
│   ├── wh_ecommerce.Warehouse/                  # SQL Database Project (9 raw, 9 silver views, 7 gold tables, 1 SP)
│   ├── sm_aether_goods_pnl.SemanticModel/       # Direct Lake Semantic Model (định dạng TMDL)
│   ├── report_3page_aether_goods.Report/        # Báo cáo Power BI 3 trang (định dạng PBIR JSON)
│   ├── lh_ecommerce.Lakehouse/                  # Metadata tầng Bronze Lakehouse
│   ├── import_raw.CopyJob/                      # Job nạp file Parquet thô
│   ├── import_order_lines.Dataflow/             # Dataflow Gen2 nạp dữ liệu
│   └── nb_import_tables.Notebook/               # Spark Notebook nạp bảng
├── gcp/                                         # Triển khai BigQuery + Dataform (Sắp tới)
├── raw/                                         # 9 file dữ liệu Parquet nguồn (~6.2 MB)
├── data_generator/                              # Script Python sinh dữ liệu giả lập có bẫy lỗi
├── reports/                                     # File .pbix (live connection), .pdf & báo cáo chẩn đoán
├── assets/                                      # Ảnh chụp màn hình 3 trang Power BI & logo thương hiệu
├── README.md                                    # Tài liệu tiếng Anh
└── README.vi.md                                 # Tài liệu tiếng Việt
```

---

## 6. Hướng Dẫn Chạy Lại Pipeline (Microsoft Fabric)

1. **Nạp dữ liệu thô:** Tải 9 file `.parquet` trong `/raw` lên `lh_ecommerce` (Lakehouse) và chạy các job nạp dữ liệu (`import_raw`, `nb_import_tables`) để đổ dữ liệu vào các bảng `raw.*` trong `wh_ecommerce`.
2. **Triển khai Warehouse:** Đồng bộ `fabric/wh_ecommerce.Warehouse` qua Fabric Git Integration, sau đó chạy lệnh:
   ```sql
   EXEC gold.usp_refresh_pnl_mart;
   ```
3. **Mở Semantic Model & Báo cáo:** Đồng bộ `sm_aether_goods_pnl` (Direct Lake) và `report_3page_aether_goods` trong Fabric Workspace, chọn bộ lọc `Is Q3? = True` và xác nhận Q3 EBITDA khớp chính xác **`$503,546.77`**.
