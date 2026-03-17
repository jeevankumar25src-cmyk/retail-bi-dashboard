"""
generate_data.py
Generates realistic synthetic retail/e-commerce data for the BI pipeline.
Outputs raw CSVs to data/raw/
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

RAW_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')
os.makedirs(RAW_DIR, exist_ok=True)

# ── CUSTOMERS ──────────────────────────────────────────────────────────────
def generate_customers(n=500):
    states = ['TX', 'CA', 'NY', 'FL', 'IL', 'WA', 'GA', 'OH', 'NC', 'AZ']
    segments = ['New', 'Returning', 'Loyal', 'At-Risk', 'VIP']
    seg_weights = [0.25, 0.35, 0.20, 0.12, 0.08]
    channels = ['Organic Search', 'Paid Search', 'Social Media', 'Email', 'Direct', 'Referral']

    customers = pd.DataFrame({
        'customer_id': [f'CUST{str(i).zfill(4)}' for i in range(1, n+1)],
        'state': np.random.choice(states, n),
        'segment': np.random.choice(segments, n, p=seg_weights),
        'acquisition_channel': np.random.choice(channels, n),
        'registration_date': [
            (datetime(2022, 1, 1) + timedelta(days=int(x))).strftime('%Y-%m-%d')
            for x in np.random.randint(0, 730, n)
        ],
        'age_group': np.random.choice(['18-24', '25-34', '35-44', '45-54', '55+'], n,
                                       p=[0.15, 0.30, 0.25, 0.18, 0.12])
    })
    return customers

# ── PRODUCTS ───────────────────────────────────────────────────────────────
def generate_products():
    categories = {
        'Electronics':    [('Wireless Headphones', 79.99, 32.00),
                           ('Smart Watch', 149.99, 55.00),
                           ('Bluetooth Speaker', 59.99, 22.00),
                           ('Phone Case', 19.99, 4.50),
                           ('USB-C Hub', 39.99, 14.00)],
        'Apparel':        [('Running Shoes', 89.99, 35.00),
                           ('Graphic Tee', 24.99, 7.00),
                           ('Denim Jacket', 69.99, 28.00),
                           ('Yoga Pants', 44.99, 16.00),
                           ('Baseball Cap', 22.99, 6.50)],
        'Home & Kitchen': [('Coffee Maker', 54.99, 20.00),
                           ('Air Fryer', 79.99, 30.00),
                           ('Cutting Board Set', 29.99, 9.00),
                           ('Scented Candles', 18.99, 5.00),
                           ('Storage Bins', 34.99, 11.00)],
        'Beauty':         [('Face Serum', 39.99, 12.00),
                           ('Lip Kit', 22.99, 7.00),
                           ('Moisturizer SPF50', 32.99, 10.00),
                           ('Hair Mask', 19.99, 6.00),
                           ('Perfume Rollerball', 27.99, 9.00)],
        'Sports':         [('Resistance Bands', 24.99, 8.00),
                           ('Foam Roller', 29.99, 10.00),
                           ('Water Bottle 32oz', 18.99, 5.50),
                           ('Jump Rope', 14.99, 3.50),
                           ('Gym Gloves', 19.99, 6.00)],
    }

    rows = []
    pid = 1
    for cat, items in categories.items():
        for name, price, cost in items:
            rows.append({
                'product_id': f'PROD{str(pid).zfill(3)}',
                'product_name': name,
                'category': cat,
                'unit_price': price,
                'unit_cost': cost,
                'margin_pct': round((price - cost) / price * 100, 1)
            })
            pid += 1
    return pd.DataFrame(rows)

# ── ORDERS ─────────────────────────────────────────────────────────────────
def generate_orders(customers, products, n=3000):
    start = datetime(2023, 1, 1)
    end   = datetime(2024, 12, 31)

    # Seasonal weights — higher in Nov/Dec (holiday), lower in Jan/Feb
    def seasonal_date():
        month_weights = [0.05, 0.05, 0.07, 0.08, 0.08, 0.08,
                         0.08, 0.08, 0.08, 0.09, 0.14, 0.12]
        month = np.random.choice(range(1, 13), p=month_weights)
        year  = np.random.choice([2023, 2024])
        day   = np.random.randint(1, 29)
        try:
            return datetime(year, month, day)
        except:
            return datetime(year, month, 1)

    statuses = ['Delivered', 'Delivered', 'Delivered', 'Returned', 'Cancelled']
    payment  = ['Credit Card', 'PayPal', 'Debit Card', 'Apple Pay', 'Buy Now Pay Later']

    orders = []
    for i in range(1, n+1):
        order_date = seasonal_date()
        cust = customers.sample(1).iloc[0]
        prod = products.sample(1).iloc[0]
        qty  = np.random.choice([1, 2, 3, 4, 5], p=[0.50, 0.25, 0.13, 0.08, 0.04])
        discount = np.random.choice([0, 0.05, 0.10, 0.15, 0.20],
                                    p=[0.55, 0.15, 0.15, 0.10, 0.05])
        revenue  = round(prod['unit_price'] * qty * (1 - discount), 2)
        cost     = round(prod['unit_cost'] * qty, 2)
        status   = np.random.choice(statuses)

        orders.append({
            'order_id':          f'ORD{str(i).zfill(5)}',
            'customer_id':       cust['customer_id'],
            'product_id':        prod['product_id'],
            'order_date':        order_date.strftime('%Y-%m-%d'),
            'order_month':       order_date.strftime('%Y-%m'),
            'order_year':        order_date.year,
            'quarter':           f"Q{(order_date.month - 1)//3 + 1}",
            'quantity':          qty,
            'unit_price':        prod['unit_price'],
            'discount_pct':      discount,
            'revenue':           revenue,
            'cogs':              cost,
            'gross_profit':      round(revenue - cost, 2),
            'order_status':      status,
            'payment_method':    np.random.choice(payment),
            'shipping_days':     np.random.choice([1, 2, 3, 4, 5, 7],
                                                  p=[0.10, 0.25, 0.30, 0.20, 0.10, 0.05]),
        })
    return pd.DataFrame(orders)

# ── RETURNS ────────────────────────────────────────────────────────────────
def generate_returns(orders):
    returned = orders[orders['order_status'] == 'Returned'].copy()
    reasons  = ['Wrong size', 'Defective product', 'Changed mind',
                 'Not as described', 'Better price found']
    returned['return_reason']   = np.random.choice(reasons, len(returned))
    returned['refund_amount']   = returned['revenue']
    returned['days_to_return']  = np.random.randint(1, 30, len(returned))
    return returned[['order_id', 'customer_id', 'product_id',
                      'order_date', 'return_reason', 'refund_amount', 'days_to_return']]

# ── MAIN ───────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("Generating data...")

    customers = generate_customers(500)
    products  = generate_products()
    orders    = generate_orders(customers, products, 3000)
    returns   = generate_returns(orders)

    customers.to_csv(f'{RAW_DIR}/customers.csv', index=False)
    products.to_csv(f'{RAW_DIR}/products.csv',   index=False)
    orders.to_csv(f'{RAW_DIR}/orders.csv',        index=False)
    returns.to_csv(f'{RAW_DIR}/returns.csv',      index=False)

    print(f"  customers : {len(customers):,} rows -> data/raw/customers.csv")
    print(f"  products  : {len(products):,} rows -> data/raw/products.csv")
    print(f"  orders    : {len(orders):,} rows -> data/raw/orders.csv")
    print(f"  returns   : {len(returns):,} rows -> data/raw/returns.csv")
    print("Done.")
