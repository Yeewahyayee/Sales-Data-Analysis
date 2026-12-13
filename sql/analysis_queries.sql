
-- Run main.py first. It creates outputs/sales_analysis.db
-- The database contains a table named: sales

-- Overall sales KPIs
SELECT
    ROUND(SUM(revenue), 2) AS total_revenue,
    COUNT(DISTINCT sale_id) AS total_orders,
    SUM(quantity) AS total_units_sold,
    ROUND(1.0 * SUM(revenue) / NULLIF(COUNT(DISTINCT sale_id), 0), 2)
        AS average_order_value
FROM sales;

-- the most revenue(product category)
SELECT
    category,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(
        100.0 * SUM(revenue) / NULLIF((SELECT SUM(revenue) FROM sales), 0),
        2
    ) AS revenue_share_pct
FROM sales
GROUP BY category
ORDER BY total_revenue DESC;

-- the most revenue(product)
SELECT
    product,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue), 2) AS total_revenue
FROM sales
GROUP BY product
ORDER BY total_revenue DESC;

-- the highest recorded revenue(month)
SELECT
    month,
    ROUND(SUM(revenue), 2) AS monthly_revenue,
    SUM(quantity) AS units_sold,
    COUNT(DISTINCT sale_id) AS total_orders
FROM sales
GROUP BY month
ORDER BY monthly_revenue DESC;

-- the most revenue(region)
SELECT
    region,
    ROUND(SUM(revenue), 2) AS total_revenue,
    COUNT(DISTINCT sale_id) AS total_orders
FROM sales
GROUP BY region
ORDER BY total_revenue DESC;

-- the most units sold (products)
SELECT
    product,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue), 2) AS total_revenue
FROM sales
GROUP BY product
ORDER BY units_sold DESC;

-- Compare revenue by category and region.
SELECT
    category,
    region,
    ROUND(SUM(revenue), 2) AS total_revenue
FROM sales
GROUP BY category, region
ORDER BY category, total_revenue DESC;
