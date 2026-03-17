-- ============================================================
-- retail_analytics.sql
-- Core analytical SQL queries for the Retail BI Dashboard
-- Compatible with: PostgreSQL, SQL Server (T-SQL), Snowflake
-- ============================================================


-- ────────────────────────────────────────────────────────────
-- 1. EXECUTIVE KPI SUMMARY
-- ────────────────────────────────────────────────────────────
SELECT
    COUNT(DISTINCT order_id)                                    AS total_orders,
    COUNT(DISTINCT customer_id)                                 AS unique_customers,
    ROUND(SUM(revenue), 2)                                      AS total_revenue,
    ROUND(SUM(gross_profit), 2)                                 AS total_gross_profit,
    ROUND(SUM(gross_profit) / NULLIF(SUM(revenue), 0) * 100, 1)AS gross_margin_pct,
    ROUND(AVG(revenue), 2)                                      AS avg_order_value,
    ROUND(SUM(CASE WHEN order_status = 'Returned'
               THEN 1.0 ELSE 0 END) / COUNT(*) * 100, 1)       AS return_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'Cancelled'
               THEN 1.0 ELSE 0 END) / COUNT(*) * 100, 1)       AS cancellation_rate_pct
FROM fact_orders
WHERE order_status = 'Delivered';


-- ────────────────────────────────────────────────────────────
-- 2. MONTHLY REVENUE TREND WITH MOM GROWTH
-- ────────────────────────────────────────────────────────────
WITH monthly_rev AS (
    SELECT
        order_month,
        order_year,
        SUM(revenue)      AS revenue,
        SUM(gross_profit) AS gross_profit,
        COUNT(order_id)   AS total_orders,
        AVG(revenue)      AS avg_order_value
    FROM fact_orders
    WHERE order_status = 'Delivered'
    GROUP BY order_month, order_year
)
SELECT
    order_month,
    order_year,
    ROUND(revenue, 2)                                                       AS revenue,
    ROUND(gross_profit, 2)                                                  AS gross_profit,
    total_orders,
    ROUND(avg_order_value, 2)                                               AS avg_order_value,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY order_month))
        / NULLIF(LAG(revenue) OVER (ORDER BY order_month), 0) * 100, 1
    )                                                                       AS mom_revenue_growth_pct
FROM monthly_rev
ORDER BY order_month;


-- ────────────────────────────────────────────────────────────
-- 3. CATEGORY PERFORMANCE SCORECARD
-- ────────────────────────────────────────────────────────────
SELECT
    category,
    COUNT(DISTINCT order_id)                                    AS total_orders,
    SUM(quantity)                                               AS units_sold,
    ROUND(SUM(revenue), 2)                                      AS total_revenue,
    ROUND(SUM(gross_profit), 2)                                 AS total_gross_profit,
    ROUND(AVG(gross_margin_pct), 1)                             AS avg_margin_pct,
    ROUND(AVG(revenue), 2)                                      AS avg_order_value,
    ROUND(SUM(revenue) / SUM(SUM(revenue)) OVER () * 100, 1)   AS revenue_share_pct,
    SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) AS returns,
    ROUND(
        SUM(CASE WHEN order_status = 'Returned' THEN 1.0 ELSE 0 END)
        / COUNT(*) * 100, 1
    )                                                           AS return_rate_pct
FROM fact_orders
GROUP BY category
ORDER BY total_revenue DESC;


-- ────────────────────────────────────────────────────────────
-- 4. TOP 10 PRODUCTS BY REVENUE & MARGIN
-- ────────────────────────────────────────────────────────────
SELECT
    product_id,
    product_name,
    category,
    SUM(quantity)                                               AS units_sold,
    ROUND(SUM(revenue), 2)                                      AS total_revenue,
    ROUND(AVG(gross_margin_pct), 1)                             AS avg_margin_pct,
    ROUND(AVG(revenue / NULLIF(quantity, 0)), 2)                AS avg_unit_price,
    COUNT(DISTINCT customer_id)                                 AS unique_buyers,
    RANK() OVER (ORDER BY SUM(revenue) DESC)                    AS revenue_rank
FROM fact_orders
WHERE order_status = 'Delivered'
GROUP BY product_id, product_name, category
ORDER BY total_revenue DESC
LIMIT 10;


-- ────────────────────────────────────────────────────────────
-- 5. CUSTOMER RFM SEGMENTATION
-- ────────────────────────────────────────────────────────────
WITH rfm_base AS (
    SELECT
        customer_id,
        MAX(order_date)                                         AS last_order_date,
        COUNT(DISTINCT order_id)                                AS frequency,
        ROUND(SUM(revenue), 2)                                  AS monetary,
        DATEDIFF('2025-01-01', MAX(order_date))                 AS recency_days
    FROM fact_orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
),
rfm_scored AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        NTILE(4) OVER (ORDER BY recency_days DESC)              AS r_score,
        NTILE(4) OVER (ORDER BY frequency)                      AS f_score,
        NTILE(4) OVER (ORDER BY monetary)                       AS m_score
    FROM rfm_base
)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    (r_score + f_score + m_score)                              AS rfm_total,
    CASE
        WHEN (r_score + f_score + m_score) >= 10 THEN 'Champions'
        WHEN (r_score + f_score + m_score) >= 8  THEN 'Loyal Customers'
        WHEN (r_score + f_score + m_score) >= 6  THEN 'Potential Loyalists'
        WHEN (r_score + f_score + m_score) >= 4  THEN 'At Risk'
        ELSE 'Lost'
    END                                                         AS rfm_segment
FROM rfm_scored
ORDER BY rfm_total DESC;


-- ────────────────────────────────────────────────────────────
-- 6. CUSTOMER LIFETIME VALUE (CLV) BY ACQUISITION CHANNEL
-- ────────────────────────────────────────────────────────────
SELECT
    c.acquisition_channel,
    COUNT(DISTINCT c.customer_id)                              AS customers,
    ROUND(AVG(cust_totals.total_revenue), 2)                   AS avg_clv,
    ROUND(SUM(cust_totals.total_revenue), 2)                   AS total_channel_revenue,
    ROUND(AVG(cust_totals.order_count), 1)                     AS avg_orders_per_customer,
    ROUND(AVG(cust_totals.avg_order_value), 2)                 AS avg_order_value
FROM dim_customers c
JOIN (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id)  AS order_count,
        SUM(revenue)              AS total_revenue,
        AVG(revenue)              AS avg_order_value
    FROM fact_orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
) cust_totals ON c.customer_id = cust_totals.customer_id
GROUP BY c.acquisition_channel
ORDER BY avg_clv DESC;


-- ────────────────────────────────────────────────────────────
-- 7. DISCOUNT IMPACT ANALYSIS
-- ────────────────────────────────────────────────────────────
SELECT
    CASE
        WHEN discount_pct = 0    THEN 'No Discount'
        WHEN discount_pct = 0.05 THEN '5%'
        WHEN discount_pct = 0.10 THEN '10%'
        WHEN discount_pct = 0.15 THEN '15%'
        WHEN discount_pct = 0.20 THEN '20%'
        ELSE 'Other'
    END                                                        AS discount_band,
    COUNT(DISTINCT order_id)                                   AS orders,
    ROUND(SUM(revenue), 2)                                     AS total_revenue,
    ROUND(AVG(revenue), 2)                                     AS avg_order_value,
    ROUND(AVG(gross_margin_pct), 1)                            AS avg_margin_pct,
    ROUND(SUM(discount_amount), 2)                             AS total_discount_given
FROM fact_orders
WHERE order_status = 'Delivered'
GROUP BY discount_pct
ORDER BY discount_pct;


-- ────────────────────────────────────────────────────────────
-- 8. GEOGRAPHIC REVENUE BY STATE
-- ────────────────────────────────────────────────────────────
SELECT
    c.state,
    COUNT(DISTINCT f.customer_id)                              AS customers,
    COUNT(DISTINCT f.order_id)                                 AS orders,
    ROUND(SUM(f.revenue), 2)                                   AS total_revenue,
    ROUND(AVG(f.revenue), 2)                                   AS avg_order_value,
    ROUND(SUM(f.gross_profit), 2)                              AS gross_profit,
    ROUND(SUM(f.revenue) / SUM(SUM(f.revenue)) OVER() * 100, 1)AS revenue_share_pct
FROM fact_orders f
JOIN dim_customers c ON f.customer_id = c.customer_id
WHERE f.order_status = 'Delivered'
GROUP BY c.state
ORDER BY total_revenue DESC;


-- ────────────────────────────────────────────────────────────
-- 9. RETURN RATE ANALYSIS
-- ────────────────────────────────────────────────────────────
SELECT
    category,
    product_name,
    COUNT(*)                                                   AS total_orders,
    SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END)AS returned_orders,
    ROUND(
        SUM(CASE WHEN order_status = 'Returned' THEN 1.0 ELSE 0 END)
        / COUNT(*) * 100, 1
    )                                                          AS return_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'Returned'
               THEN revenue ELSE 0 END), 2)                    AS revenue_at_risk
FROM fact_orders
GROUP BY category, product_name
HAVING COUNT(*) >= 10
ORDER BY return_rate_pct DESC;


-- ────────────────────────────────────────────────────────────
-- 10. YEAR-OVER-YEAR REVENUE COMPARISON
-- ────────────────────────────────────────────────────────────
WITH yearly AS (
    SELECT
        order_year,
        quarter,
        ROUND(SUM(revenue), 2)      AS revenue,
        ROUND(SUM(gross_profit), 2) AS gross_profit,
        COUNT(DISTINCT order_id)    AS orders
    FROM fact_orders
    WHERE order_status = 'Delivered'
    GROUP BY order_year, quarter
)
SELECT
    curr.quarter,
    curr.order_year                                            AS current_year,
    curr.revenue                                               AS current_revenue,
    prev.revenue                                               AS prior_revenue,
    ROUND(
        (curr.revenue - prev.revenue)
        / NULLIF(prev.revenue, 0) * 100, 1
    )                                                          AS yoy_growth_pct
FROM yearly curr
LEFT JOIN yearly prev
    ON curr.quarter = prev.quarter
    AND curr.order_year = prev.order_year + 1
ORDER BY curr.order_year, curr.quarter;
