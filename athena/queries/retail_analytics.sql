
-- ============================================================
-- RETAIL DATA CONVERSATIONAL ANALYTICS
-- Business SQL Analytics
-- Engine: DuckDB
-- Data Layer: Gold
-- ============================================================


-- 1. OVERALL BUSINESS PERFORMANCE
SELECT
    total_orders,
    unique_customers,
    total_revenue,
    average_order_value,
    minimum_order_value,
    maximum_order_value
FROM read_parquet('data/gold/gold_sales_summary.parquet');


-- 2. TOP 10 PRODUCTS BY REVENUE
SELECT
    product_id,
    product_name,
    category,
    units_sold,
    total_orders,
    total_revenue,
    profit_estimate
FROM read_parquet('data/gold/gold_product_performance.parquet')
ORDER BY total_revenue DESC
LIMIT 10;


-- 3. TOP 10 CUSTOMERS BY SPENDING
SELECT
    customer_id,
    first_name,
    last_name,
    city,
    customer_segment,
    total_orders,
    total_spent,
    average_order_value
FROM read_parquet('data/gold/gold_customer_analytics.parquet')
ORDER BY total_spent DESC
LIMIT 10;


-- 4. DAILY SALES TREND
SELECT
    sales_date,
    total_orders,
    unique_customers,
    total_revenue,
    average_order_value
FROM read_parquet('data/gold/gold_daily_sales.parquet')
ORDER BY sales_date;


-- 5. PAYMENT METHOD PERFORMANCE
SELECT
    payment_method,
    payment_status,
    total_payments,
    total_payment_amount,
    average_payment_amount
FROM read_parquet('data/gold/gold_payment_analytics.parquet')
ORDER BY total_payment_amount DESC;



-- 6. TOTAL REVENUE BY PRODUCT CATEGORY
SELECT
    p.category,
    ROUND(SUM(oi.line_total), 2) AS category_revenue,
    COUNT(DISTINCT oi.order_id) AS category_orders,
    SUM(oi.quantity) AS total_units_sold
FROM read_parquet('data/silver/order_items.parquet') oi
JOIN read_parquet('data/silver/products.parquet') p
    ON oi.product_id = p.product_id
GROUP BY p.category
ORDER BY category_revenue DESC;

-- 7. CUSTOMER SEGMENT DISTRIBUTION
SELECT
    customer_segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(total_spent), 2) AS average_customer_spending
FROM read_parquet('data/gold/gold_customer_analytics.parquet')
GROUP BY customer_segment
ORDER BY customer_count DESC;


-- 8. MONTHLY SALES PERFORMANCE
SELECT
    DATE_TRUNC('month', sales_date) AS sales_month,
    SUM(total_revenue) AS monthly_revenue,
    SUM(total_orders) AS monthly_orders
FROM read_parquet('data/gold/gold_daily_sales.parquet')
GROUP BY sales_month
ORDER BY sales_month;


-- 9. HIGH-VALUE CUSTOMERS
SELECT
    customer_id,
    first_name,
    last_name,
    customer_segment,
    total_spent
FROM read_parquet('data/gold/gold_customer_analytics.parquet')
WHERE total_spent >= (
    SELECT QUANTILE_CONT(total_spent, 0.90)
    FROM read_parquet('data/gold/gold_customer_analytics.parquet')
)
ORDER BY total_spent DESC;


-- 10. PAYMENT METHOD SHARE
SELECT
    payment_method,
    total_payments,
    total_payment_amount,
    ROUND(
        100.0 * total_payment_amount /
        SUM(total_payment_amount) OVER (),
        2
    ) AS payment_amount_percentage
FROM read_parquet('data/gold/gold_payment_analytics.parquet')
ORDER BY payment_amount_percentage DESC;
