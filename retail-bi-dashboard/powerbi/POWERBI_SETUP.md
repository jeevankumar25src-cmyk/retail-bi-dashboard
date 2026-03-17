# Power BI Setup Guide

## Overview

This guide explains how to connect the processed CSV files to Power BI Desktop
and build the retail dashboard with the recommended visuals.

---

## Step 1 — Load Data into Power BI

1. Open **Power BI Desktop**
2. Click **Home → Get Data → Text/CSV**
3. Load these four files from `data/processed/`:
   - `fact_orders.csv` → rename to `FactOrders`
   - `dim_customers.csv` → rename to `DimCustomers`
   - `dim_products.csv` → rename to `DimProducts`
   - `monthly_summary.csv` → rename to `MonthlySummary`

---

## Step 2 — Set Up Relationships (Model View)

In the **Model** tab, create these relationships:

| From Table     | From Column   | To Table     | To Column   | Cardinality |
|----------------|---------------|--------------|-------------|-------------|
| FactOrders     | customer_id   | DimCustomers | customer_id | Many-to-One |
| FactOrders     | product_id    | DimProducts  | product_id  | Many-to-One |

---

## Step 3 — DAX Measures

Create a dedicated **Measures** table (Enter Data → blank table named `_Measures`).
Then add these DAX measures:

```dax
-- Core KPIs
Total Revenue =
    CALCULATE(SUM(FactOrders[revenue]),
              FactOrders[order_status] = "Delivered")

Total Gross Profit =
    CALCULATE(SUM(FactOrders[gross_profit]),
              FactOrders[order_status] = "Delivered")

Gross Margin % =
    DIVIDE([Total Gross Profit], [Total Revenue], 0) * 100

Total Orders =
    CALCULATE(COUNTROWS(FactOrders),
              FactOrders[order_status] = "Delivered")

Avg Order Value =
    DIVIDE([Total Revenue], [Total Orders], 0)

Return Rate % =
    DIVIDE(
        CALCULATE(COUNTROWS(FactOrders), FactOrders[order_status] = "Returned"),
        COUNTROWS(FactOrders),
        0
    ) * 100

Cancellation Rate % =
    DIVIDE(
        CALCULATE(COUNTROWS(FactOrders), FactOrders[order_status] = "Cancelled"),
        COUNTROWS(FactOrders),
        0
    ) * 100

Unique Customers =
    DISTINCTCOUNT(FactOrders[customer_id])

-- MOM Revenue Growth
Revenue MoM Growth % =
VAR CurrentMonth = [Total Revenue]
VAR PreviousMonth =
    CALCULATE(
        [Total Revenue],
        DATEADD(FactOrders[order_date], -1, MONTH)
    )
RETURN
    DIVIDE(CurrentMonth - PreviousMonth, PreviousMonth, 0) * 100

-- YOY Revenue
Revenue YoY Growth % =
VAR CurrentYear = [Total Revenue]
VAR PriorYear =
    CALCULATE(
        [Total Revenue],
        SAMEPERIODLASTYEAR(FactOrders[order_date])
    )
RETURN
    DIVIDE(CurrentYear - PriorYear, PriorYear, 0) * 100

-- Customer Lifetime Value
Avg Customer LTV =
    AVERAGEX(
        DimCustomers,
        DimCustomers[clv_estimate]
    )
```

---

## Step 4 — Recommended Dashboard Pages

### Page 1: Executive Summary
| Visual              | Fields                                      |
|---------------------|---------------------------------------------|
| Card (x5)           | Total Revenue, Gross Margin %, Total Orders, AOV, Return Rate % |
| Line Chart          | order_month → Total Revenue + Gross Profit  |
| Bar Chart           | category → Total Revenue                    |
| Donut Chart         | order_status → count                        |

### Page 2: Product Performance
| Visual              | Fields                                      |
|---------------------|---------------------------------------------|
| Matrix Table        | category, product_name → Revenue, Margin %, Units Sold |
| Scatter Plot        | X: avg_order_value, Y: gross_margin_pct, Size: total orders |
| Bar Chart           | Top 10 products by revenue                  |
| Slicer              | category                                    |

### Page 3: Customer Intelligence
| Visual              | Fields                                      |
|---------------------|---------------------------------------------|
| Bar Chart           | rfm_segment → count + revenue               |
| Bar Chart           | acquisition_channel → Avg CLV               |
| Map                 | state → Total Revenue                       |
| Table               | segment, age_group → revenue breakdown      |

### Page 4: Time Intelligence
| Visual              | Fields                                      |
|---------------------|---------------------------------------------|
| Line Chart          | order_month → Revenue MoM Growth %          |
| Clustered Bar       | quarter → 2023 vs 2024 revenue              |
| Heatmap (Matrix)    | day_of_week × order_month → order count     |
| Slicer              | order_year                                  |

---

## Step 5 — Recommended Formatting

- **Theme**: Use Power BI's built-in "Executive" theme or "Colorblind safe"
- **Colors**: Stick to 2-3 accent colors (blue for revenue, green for profit, red for returns)
- **Font**: Segoe UI throughout
- **Background**: White (#FFFFFF) report pages — clean and recruiter-friendly
- **Titles**: Bold, 12pt, left-aligned on every visual

---

## Exporting for Portfolio

1. **File → Export → Export to PDF** — attach to resume applications
2. **Publish to Power BI Service** (free account) — share live link in GitHub README
3. **Screenshot each page** and add to `docs/` folder — display in README
