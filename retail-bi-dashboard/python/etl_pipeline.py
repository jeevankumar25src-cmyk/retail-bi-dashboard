"""
etl_pipeline.py
Reads raw CSVs, applies transformations, validates data quality,
and outputs clean processed files + a Power BI-ready master fact table.
"""

import pandas as pd
import numpy as np
import os
import json
from datetime import datetime

RAW_DIR  = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')
PROC_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')
os.makedirs(PROC_DIR, exist_ok=True)

# ── EXTRACT ────────────────────────────────────────────────────────────────
def extract():
    print("[EXTRACT] Loading raw data...")
    customers = pd.read_csv(f'{RAW_DIR}/customers.csv')
    products  = pd.read_csv(f'{RAW_DIR}/products.csv')
    orders    = pd.read_csv(f'{RAW_DIR}/orders.csv')
    returns   = pd.read_csv(f'{RAW_DIR}/returns.csv')
    print(f"  Orders    : {len(orders):,} rows")
    print(f"  Customers : {len(customers):,} rows")
    print(f"  Products  : {len(products):,} rows")
    print(f"  Returns   : {len(returns):,} rows")
    return customers, products, orders, returns

# ── VALIDATE ───────────────────────────────────────────────────────────────
def validate(customers, products, orders):
    print("\n[VALIDATE] Running data quality checks...")
    issues = []

    # Null checks
    for df, name in [(customers, 'customers'), (products, 'products'), (orders, 'orders')]:
        nulls = df.isnull().sum()
        if nulls.any():
            issues.append(f"  WARNING: Nulls in {name}: {nulls[nulls > 0].to_dict()}")

    # Revenue sanity
    neg_rev = orders[orders['revenue'] <= 0]
    if len(neg_rev):
        issues.append(f"  WARNING: {len(neg_rev)} orders with non-positive revenue")

    # Referential integrity
    orphan_orders = orders[~orders['customer_id'].isin(customers['customer_id'])]
    if len(orphan_orders):
        issues.append(f"  WARNING: {len(orphan_orders)} orders with unknown customer_id")

    orphan_products = orders[~orders['product_id'].isin(products['product_id'])]
    if len(orphan_products):
        issues.append(f"  WARNING: {len(orphan_products)} orders with unknown product_id")

    if issues:
        for i in issues:
            print(i)
    else:
        print("  All checks passed.")

    return len(issues) == 0

# ── TRANSFORM ──────────────────────────────────────────────────────────────
def transform(customers, products, orders, returns):
    print("\n[TRANSFORM] Applying transformations...")

    # --- Clean orders ---
    orders['order_date'] = pd.to_datetime(orders['order_date'])
    orders['week']       = orders['order_date'].dt.isocalendar().week.astype(int)
    orders['day_of_week']= orders['order_date'].dt.day_name()
    orders['is_weekend'] = orders['order_date'].dt.dayofweek >= 5
    orders['is_returned']= orders['order_status'] == 'Returned'
    orders['is_cancelled']= orders['order_status'] == 'Cancelled'

    # --- Mark return flag ---
    returned_ids = returns['order_id'].tolist()
    orders['has_return'] = orders['order_id'].isin(returned_ids)

    # --- Customer features ---
    customers['registration_date'] = pd.to_datetime(customers['registration_date'])
    customers['days_since_reg'] = (datetime(2025, 1, 1) - customers['registration_date']).dt.days

    # --- Customer order aggregates (for RFM) ---
    delivered = orders[orders['order_status'] == 'Delivered']
    cust_agg = delivered.groupby('customer_id').agg(
        total_orders    = ('order_id', 'count'),
        total_revenue   = ('revenue', 'sum'),
        avg_order_value = ('revenue', 'mean'),
        last_order_date = ('order_date', 'max'),
        first_order_date= ('order_date', 'min'),
    ).reset_index()
    cust_agg['avg_order_value'] = cust_agg['avg_order_value'].round(2)
    cust_agg['total_revenue']   = cust_agg['total_revenue'].round(2)
    cust_agg['clv_estimate']    = (cust_agg['avg_order_value'] * cust_agg['total_orders'] * 1.3).round(2)

    # RFM Scoring
    snapshot = delivered['order_date'].max()
    cust_agg['recency_days'] = (snapshot - cust_agg['last_order_date']).dt.days
    cust_agg['r_score'] = pd.qcut(cust_agg['recency_days'],    4, labels=[4,3,2,1], duplicates='drop').astype(int)
    cust_agg['f_score'] = pd.qcut(cust_agg['total_orders'],    4, labels=[1,2,3,4], duplicates='drop').astype(int)
    cust_agg['m_score'] = pd.qcut(cust_agg['total_revenue'],   4, labels=[1,2,3,4], duplicates='drop').astype(int)
    cust_agg['rfm_score']= cust_agg['r_score'] + cust_agg['f_score'] + cust_agg['m_score']

    def rfm_segment(score):
        if score >= 10: return 'Champions'
        elif score >= 8: return 'Loyal Customers'
        elif score >= 6: return 'Potential Loyalists'
        elif score >= 4: return 'At Risk'
        else: return 'Lost'

    cust_agg['rfm_segment'] = cust_agg['rfm_score'].apply(rfm_segment)
    customers = customers.merge(cust_agg, on='customer_id', how='left')

    # --- Master fact table (Power BI ready) ---
    fact = orders.merge(customers[['customer_id','state','segment','acquisition_channel',
                                    'age_group','rfm_segment','clv_estimate']],
                        on='customer_id', how='left')
    fact = fact.merge(products[['product_id','product_name','category','unit_cost','margin_pct']],
                      on='product_id', how='left')

    # Additional KPIs
    fact['gross_margin_pct']  = ((fact['revenue'] - fact['cogs']) / fact['revenue'] * 100).round(1)
    fact['revenue_per_unit']  = (fact['revenue'] / fact['quantity']).round(2)
    fact['discount_amount']   = (fact['unit_price'] * fact['quantity'] * fact['discount_pct']).round(2)

    print(f"  Fact table  : {len(fact):,} rows, {len(fact.columns)} columns")
    print(f"  Customers   : {len(customers):,} rows with RFM segments")
    return customers, products, fact, orders

# ── KPI SUMMARY ────────────────────────────────────────────────────────────
def compute_kpis(fact):
    delivered = fact[fact['order_status'] == 'Delivered']
    total_rev     = delivered['revenue'].sum()
    total_profit  = delivered['gross_profit'].sum()
    total_orders  = len(delivered)
    aov           = total_rev / total_orders if total_orders else 0
    return_rate   = len(fact[fact['order_status'] == 'Returned']) / len(fact) * 100
    cancel_rate   = len(fact[fact['order_status'] == 'Cancelled']) / len(fact) * 100
    top_category  = delivered.groupby('category')['revenue'].sum().idxmax()

    kpis = {
        'total_revenue':        round(total_rev, 2),
        'total_gross_profit':   round(total_profit, 2),
        'gross_margin_pct':     round(total_profit / total_rev * 100, 1),
        'total_orders':         total_orders,
        'avg_order_value':      round(aov, 2),
        'return_rate_pct':      round(return_rate, 1),
        'cancellation_rate_pct':round(cancel_rate, 1),
        'top_category':         top_category,
        'unique_customers':     fact['customer_id'].nunique(),
        'generated_at':         datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    return kpis

# ── LOAD ───────────────────────────────────────────────────────────────────
def load(customers, products, fact, kpis):
    print("\n[LOAD] Writing processed files...")

    fact.to_csv(f'{PROC_DIR}/fact_orders.csv', index=False)
    customers.to_csv(f'{PROC_DIR}/dim_customers.csv', index=False)
    products.to_csv(f'{PROC_DIR}/dim_products.csv', index=False)

    # Monthly summary
    monthly = fact[fact['order_status'] == 'Delivered'].groupby('order_month').agg(
        revenue      = ('revenue', 'sum'),
        gross_profit = ('gross_profit', 'sum'),
        orders       = ('order_id', 'count'),
        aov          = ('revenue', 'mean'),
        customers    = ('customer_id', 'nunique')
    ).round(2).reset_index()
    monthly['mom_revenue_growth'] = monthly['revenue'].pct_change().mul(100).round(1)
    monthly.to_csv(f'{PROC_DIR}/monthly_summary.csv', index=False)

    # Category summary
    cat_summary = fact[fact['order_status'] == 'Delivered'].groupby('category').agg(
        revenue      = ('revenue', 'sum'),
        gross_profit = ('gross_profit', 'sum'),
        orders       = ('order_id', 'count'),
        avg_margin   = ('gross_margin_pct', 'mean')
    ).round(2).reset_index().sort_values('revenue', ascending=False)
    cat_summary.to_csv(f'{PROC_DIR}/category_summary.csv', index=False)

    # KPIs JSON
    with open(f'{PROC_DIR}/kpis.json', 'w') as f:
        json.dump(kpis, f, indent=2)

    print(f"  fact_orders.csv      -> {len(fact):,} rows")
    print(f"  dim_customers.csv    -> {len(customers):,} rows")
    print(f"  dim_products.csv     -> {len(products):,} rows")
    print(f"  monthly_summary.csv  -> {len(monthly):,} rows")
    print(f"  category_summary.csv -> {len(cat_summary):,} rows")
    print(f"  kpis.json            -> written")

# ── PIPELINE ENTRY ─────────────────────────────────────────────────────────
def run_pipeline():
    print("=" * 55)
    print("  RETAIL BI PIPELINE — ETL RUN")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 55)

    customers, products, orders, returns = extract()
    validate(customers, products, orders)
    customers, products, fact, orders = transform(customers, products, orders, returns)
    kpis = compute_kpis(fact)
    load(customers, products, fact, kpis)

    print("\n[KPIs SNAPSHOT]")
    for k, v in kpis.items():
        if k != 'generated_at':
            print(f"  {k:<30} {v}")

    print("\nPipeline completed successfully.")
    return fact, kpis

if __name__ == '__main__':
    run_pipeline()
