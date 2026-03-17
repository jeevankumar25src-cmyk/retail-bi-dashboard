# Retail Sales Intelligence Dashboard

An end-to-end Business Intelligence project built with **Python, SQL, and Power BI** — covering data generation, ETL pipeline, analytical SQL queries, RFM customer segmentation, and a Power BI dashboard layer.

---

## Project Overview

| Item | Detail |
|---|---|
| **Domain** | Retail / E-Commerce |
| **Stack** | Python · SQL · Power BI · Pandas · Matplotlib |
| **Dataset** | Synthetic: 3,000 orders · 500 customers · 25 products · 2 years |
| **Pipeline** | Raw CSV → ETL → Processed fact/dim tables → Power BI |
| **Key Skills** | ETL, Data Modeling, RFM Segmentation, DAX, BI Dashboard Design |

---

## Business Problem

Retail decision-makers need a single source of truth across sales, products, customers, and returns. This project simulates that real-world challenge — building a full pipeline from raw transactional data to an executive-ready Power BI dashboard.

---

## Architecture

```
data/raw/              ← Synthetic source data (CSV)
    orders.csv
    customers.csv
    products.csv
    returns.csv
         │
         ▼
python/etl_pipeline.py ← Extract · Validate · Transform · Load
         │
         ▼
data/processed/        ← Clean, enriched output files
    fact_orders.csv    ← Master fact table (35 columns, Power BI ready)
    dim_customers.csv  ← With RFM scores & CLV
    dim_products.csv
    monthly_summary.csv
    kpis.json
         │
         ▼
sql/retail_analytics.sql  ← 10 analytical queries
powerbi/                  ← DAX measures + dashboard setup guide
docs/                     ← Auto-generated charts
```

---

## KPI Snapshot (from last pipeline run)

| KPI | Value |
|---|---|
| Total Revenue | $146,559 |
| Gross Margin % | 63.6% |
| Total Delivered Orders | 1,805 |
| Avg Order Value | $81.20 |
| Unique Customers | 498 |
| Return Rate | 20.5% |
| Top Category | Electronics |

---

## Charts

### Monthly Revenue & Gross Profit Trend
![Revenue Trend](docs/chart_revenue_trend.png)

### Revenue by Category
![Category Revenue](docs/chart_category_revenue.png)

### RFM Customer Segmentation
![RFM Segments](docs/chart_rfm_segments.png)

### Discount Impact on Revenue & Margin
![Discount Impact](docs/chart_discount_impact.png)

---

## SQL Highlights

The `sql/retail_analytics.sql` file contains 10 production-ready queries:

1. Executive KPI Summary
2. Monthly Revenue Trend with MoM Growth (Window Functions)
3. Category Performance Scorecard with Revenue Share %
4. Top 10 Products by Revenue & Margin
5. RFM Customer Segmentation (NTILE scoring)
6. Customer Lifetime Value by Acquisition Channel
7. Discount Impact Analysis
8. Geographic Revenue by State
9. Return Rate Analysis
10. Year-over-Year Revenue Comparison

---

## Power BI Dashboard

The Power BI layer includes:

- **4 dashboard pages**: Executive Summary · Product Performance · Customer Intelligence · Time Intelligence
- **DAX measures**: Total Revenue, Gross Margin %, AOV, Return Rate %, MoM Growth %, YoY Growth %, Avg CLV
- **Star schema**: FactOrders connected to DimCustomers and DimProducts

See [`powerbi/POWERBI_SETUP.md`](powerbi/POWERBI_SETUP.md) for full setup instructions.

---

## How to Run

```bash
# 1. Clone the repo
git clone https://github.com/jeevankumar25src-cmyk/retail-bi-dashboard.git
cd retail-bi-dashboard

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate synthetic data
python python/generate_data.py

# 4. Run ETL pipeline
python python/etl_pipeline.py

# 5. Generate analytics charts
python python/analytics.py

# 6. Open Power BI
# Load files from data/processed/ and follow powerbi/POWERBI_SETUP.md
```

---

## Key Technical Concepts Demonstrated

- **ETL pipeline design** with extract, validate, transform, and load stages
- **Data quality validation** — null checks, referential integrity, revenue sanity checks
- **Star schema modeling** — fact and dimension table separation
- **RFM segmentation** — Recency, Frequency, Monetary scoring with NTILE
- **Advanced SQL** — Window functions, CTEs, LAG, NTILE, RANK, DATEADD
- **DAX measures** — Time intelligence (MoM, YoY), CALCULATE, DIVIDE, DATEADD
- **Python data automation** — Pandas, NumPy, Matplotlib charting pipeline

---

## Tech Stack

![Python](https://img.shields.io/badge/Python-3.11-blue)
![SQL](https://img.shields.io/badge/SQL-PostgreSQL%20%7C%20Snowflake-lightblue)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX%20%7C%20Star%20Schema-yellow)
![Pandas](https://img.shields.io/badge/Pandas-2.1-green)

---

## Author

**Jeevankumar N** — Data Analyst | Business Analyst | Data Engineer
Dallas, TX · [LinkedIn](https://linkedin.com/in/jeevankumar-n) · [GitHub](https://github.com/jeevankumar25src-cmyk)
