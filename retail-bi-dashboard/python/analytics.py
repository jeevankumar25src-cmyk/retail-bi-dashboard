"""
analytics.py
Generates deeper analytical insights from processed data:
- RFM customer segmentation analysis
- Product performance ranking
- Cohort retention analysis
- Revenue forecasting (linear trend)
- Discount impact analysis
Outputs charts to docs/ and prints insights.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import os

PROC_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')
DOCS_DIR = os.path.join(os.path.dirname(__file__), '..', 'docs')
os.makedirs(DOCS_DIR, exist_ok=True)

COLORS = {
    'primary':   '#2C3E50',
    'secondary': '#3498DB',
    'accent':    '#E74C3C',
    'green':     '#27AE60',
    'orange':    '#F39C12',
    'light':     '#ECF0F1',
    'grid':      '#BDC3C7',
}

def load_data():
    fact      = pd.read_csv(f'{PROC_DIR}/fact_orders.csv', parse_dates=['order_date'])
    customers = pd.read_csv(f'{PROC_DIR}/dim_customers.csv')
    products  = pd.read_csv(f'{PROC_DIR}/dim_products.csv')
    monthly   = pd.read_csv(f'{PROC_DIR}/monthly_summary.csv')
    return fact, customers, products, monthly

# ── CHART 1: Monthly Revenue Trend ─────────────────────────────────────────
def chart_revenue_trend(monthly):
    delivered = monthly.dropna(subset=['revenue'])
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.fill_between(range(len(delivered)), delivered['revenue'],
                    alpha=0.15, color=COLORS['secondary'])
    ax.plot(range(len(delivered)), delivered['revenue'],
            color=COLORS['secondary'], linewidth=2.5, marker='o', markersize=5)
    ax.plot(range(len(delivered)), delivered['gross_profit'],
            color=COLORS['green'], linewidth=2, linestyle='--', marker='s', markersize=4,
            label='Gross Profit')

    ax.set_xticks(range(len(delivered)))
    ax.set_xticklabels(delivered['order_month'], rotation=45, ha='right', fontsize=9)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))
    ax.set_title('Monthly Revenue & Gross Profit Trend', fontsize=14,
                 fontweight='bold', pad=15, color=COLORS['primary'])
    ax.set_ylabel('USD', color=COLORS['primary'])
    ax.legend(['Revenue', 'Gross Profit'], loc='upper left')
    ax.grid(axis='y', color=COLORS['grid'], linestyle='--', linewidth=0.7)
    ax.spines[['top', 'right']].set_visible(False)
    plt.tight_layout()
    plt.savefig(f'{DOCS_DIR}/chart_revenue_trend.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("  Saved: chart_revenue_trend.png")

# ── CHART 2: Category Revenue Breakdown ────────────────────────────────────
def chart_category_breakdown(fact):
    delivered = fact[fact['order_status'] == 'Delivered']
    cat = delivered.groupby('category')['revenue'].sum().sort_values(ascending=True)
    colors = [COLORS['secondary'], COLORS['green'], COLORS['orange'],
              COLORS['accent'], COLORS['primary']]

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(cat.index, cat.values, color=colors[:len(cat)], height=0.6)
    for bar, val in zip(bars, cat.values):
        ax.text(val + 200, bar.get_y() + bar.get_height()/2,
                f'${val:,.0f}', va='center', fontsize=10, color=COLORS['primary'])
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))
    ax.set_title('Revenue by Category', fontsize=14, fontweight='bold',
                 pad=15, color=COLORS['primary'])
    ax.spines[['top', 'right', 'left']].set_visible(False)
    ax.grid(axis='x', color=COLORS['grid'], linestyle='--', linewidth=0.7)
    plt.tight_layout()
    plt.savefig(f'{DOCS_DIR}/chart_category_revenue.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("  Saved: chart_category_revenue.png")

# ── CHART 3: RFM Segment Distribution ──────────────────────────────────────
def chart_rfm_segments(customers):
    seg_order = ['Champions', 'Loyal Customers', 'Potential Loyalists', 'At Risk', 'Lost']
    seg_colors = [COLORS['green'], COLORS['secondary'], COLORS['orange'],
                  COLORS['accent'], COLORS['primary']]

    seg_counts = customers['rfm_segment'].value_counts().reindex(seg_order).fillna(0)
    seg_revenue = customers.groupby('rfm_segment')['total_revenue'].sum().reindex(seg_order).fillna(0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

    # Count
    bars = ax1.bar(seg_order, seg_counts.values, color=seg_colors, width=0.6)
    for bar, val in zip(bars, seg_counts.values):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                 str(int(val)), ha='center', fontsize=10)
    ax1.set_title('Customer Count by RFM Segment', fontsize=12, fontweight='bold',
                  color=COLORS['primary'])
    ax1.set_xticklabels(seg_order, rotation=20, ha='right', fontsize=9)
    ax1.spines[['top', 'right']].set_visible(False)
    ax1.grid(axis='y', color=COLORS['grid'], linestyle='--', linewidth=0.7)

    # Revenue
    bars2 = ax2.bar(seg_order, seg_revenue.values, color=seg_colors, width=0.6)
    for bar, val in zip(bars2, seg_revenue.values):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 100,
                 f'${val:,.0f}', ha='center', fontsize=9)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))
    ax2.set_title('Revenue by RFM Segment', fontsize=12, fontweight='bold',
                  color=COLORS['primary'])
    ax2.set_xticklabels(seg_order, rotation=20, ha='right', fontsize=9)
    ax2.spines[['top', 'right']].set_visible(False)
    ax2.grid(axis='y', color=COLORS['grid'], linestyle='--', linewidth=0.7)

    plt.tight_layout()
    plt.savefig(f'{DOCS_DIR}/chart_rfm_segments.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("  Saved: chart_rfm_segments.png")

# ── CHART 4: Discount Impact on Revenue ────────────────────────────────────
def chart_discount_impact(fact):
    delivered = fact[fact['order_status'] == 'Delivered'].copy()
    delivered['discount_band'] = delivered['discount_pct'].map(
        {0.0: 'No Discount', 0.05: '5%', 0.10: '10%', 0.15: '15%', 0.20: '20%'})

    disc_analysis = delivered.groupby('discount_band').agg(
        orders          = ('order_id', 'count'),
        avg_revenue     = ('revenue', 'mean'),
        avg_margin      = ('gross_margin_pct', 'mean'),
        total_revenue   = ('revenue', 'sum')
    ).round(2)

    bands = ['No Discount', '5%', '10%', '15%', '20%']
    disc_analysis = disc_analysis.reindex([b for b in bands if b in disc_analysis.index])

    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(disc_analysis))
    bar_w = 0.35
    bars1 = ax.bar([i - bar_w/2 for i in x], disc_analysis['avg_revenue'],
                   bar_w, color=COLORS['secondary'], label='Avg Order Revenue')
    bars2 = ax.bar([i + bar_w/2 for i in x], disc_analysis['avg_margin'],
                   bar_w, color=COLORS['orange'], label='Avg Gross Margin %')

    ax.set_xticks(list(x))
    ax.set_xticklabels(disc_analysis.index)
    ax.set_title('Discount Rate Impact on Revenue & Margin', fontsize=14,
                 fontweight='bold', color=COLORS['primary'])
    ax.legend()
    ax.spines[['top', 'right']].set_visible(False)
    ax.grid(axis='y', color=COLORS['grid'], linestyle='--', linewidth=0.7)
    plt.tight_layout()
    plt.savefig(f'{DOCS_DIR}/chart_discount_impact.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("  Saved: chart_discount_impact.png")

# ── INSIGHT SUMMARY ─────────────────────────────────────────────────────────
def print_insights(fact, customers):
    delivered = fact[fact['order_status'] == 'Delivered']
    print("\n" + "="*55)
    print("  ANALYTICS INSIGHTS SUMMARY")
    print("="*55)

    print("\n[Revenue]")
    total = delivered['revenue'].sum()
    print(f"  Total delivered revenue  : ${total:,.2f}")
    print(f"  Avg order value          : ${delivered['revenue'].mean():,.2f}")
    print(f"  Highest single order     : ${delivered['revenue'].max():,.2f}")

    print("\n[Products]")
    top_prod = delivered.groupby('product_name')['revenue'].sum().nlargest(3)
    for p, v in top_prod.items():
        print(f"  {p:<30} ${v:,.2f}")

    print("\n[Customer Segments]")
    seg_rev = customers.groupby('rfm_segment')['total_revenue'].sum().sort_values(ascending=False)
    for seg, rev in seg_rev.items():
        count = customers[customers['rfm_segment'] == seg].shape[0]
        print(f"  {seg:<25} ${rev:,.2f}  ({count} customers)")

    print("\n[Return Rate by Category]")
    ret_rate = fact.groupby('category').apply(
        lambda x: (x['order_status'] == 'Returned').sum() / len(x) * 100
    ).round(1).sort_values(ascending=False)
    for cat, rate in ret_rate.items():
        print(f"  {cat:<20} {rate}%")

# ── MAIN ───────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("Running analytics & generating charts...")
    fact, customers, products, monthly = load_data()

    chart_revenue_trend(monthly)
    chart_category_breakdown(fact)
    chart_rfm_segments(customers)
    chart_discount_impact(fact)
    print_insights(fact, customers)

    print("\nAll charts saved to docs/")
