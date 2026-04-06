-- =========================================
-- FILE: queries.sql
-- PURPOSE: Business-driven SQL analysis on Olist dataset
-- =========================================


-- 1. Monthly Revenue
-- Business Purpose: Track revenue trends over time to evaluate growth and seasonality
SELECT 
    DATE_TRUNC('month', o.order_purchase_timestamp) AS order_month,
    SUM(p.payment_value) AS total_revenue
FROM orders o
JOIN payments p ON o.order_id = p.order_id
WHERE o.order_status = 'delivered'
GROUP BY order_month
ORDER BY order_month;



-- 2. New vs Repeat Customers
-- Business Purpose: Understand customer retention by separating first-time vs returning users
WITH first_purchase AS (
    SELECT 
        customer_unique_id,
        MIN(order_purchase_timestamp) AS first_purchase_date
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    GROUP BY customer_unique_id
)

SELECT 
    DATE_TRUNC('month', o.order_purchase_timestamp) AS order_month,
    COUNT(DISTINCT CASE 
        WHEN o.order_purchase_timestamp = fp.first_purchase_date THEN c.customer_unique_id 
    END) AS new_customers,
    COUNT(DISTINCT CASE 
        WHEN o.order_purchase_timestamp > fp.first_purchase_date THEN c.customer_unique_id 
    END) AS repeat_customers
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
LEFT JOIN first_purchase fp ON c.customer_unique_id = fp.customer_unique_id
GROUP BY order_month
ORDER BY order_month;



-- 3. Top 10 Customers by Lifetime Value
-- Business Purpose: Identify high-value customers contributing most revenue
SELECT 
    c.customer_unique_id,
    SUM(p.payment_value) AS total_spend
FROM orders o
JOIN payments p ON o.order_id = p.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_unique_id
ORDER BY total_spend DESC
LIMIT 10;



-- 4. Average Order Value (AOV) per Month
-- Business Purpose: Measure average transaction size over time
SELECT 
    DATE_TRUNC('month', o.order_purchase_timestamp) AS order_month,
    AVG(p.payment_value) AS avg_order_value
FROM orders o
JOIN payments p ON o.order_id = p.order_id
WHERE o.order_status = 'delivered'
GROUP BY order_month
ORDER BY order_month;



-- 5. Cohort Size (First Purchase Month)
-- Business Purpose: Track customer acquisition by cohort
WITH first_purchase AS (
    SELECT 
        c.customer_unique_id,
        MIN(o.order_purchase_timestamp) AS first_purchase_date
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    GROUP BY c.customer_unique_id
)

SELECT 
    DATE_TRUNC('month', first_purchase_date) AS cohort_month,
    COUNT(DISTINCT customer_unique_id) AS cohort_size
FROM first_purchase
GROUP BY cohort_month
ORDER BY cohort_month;



-- 6. Churn Flag (Single Purchase Customers)
-- Business Purpose: Identify customers who churn after first purchase
SELECT 
    c.customer_unique_id,
    COUNT(o.order_id) AS order_count
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_unique_id
HAVING COUNT(o.order_id) = 1;



-- 7. Funnel Conversion by Order Status
-- Business Purpose: Identify drop-offs across order lifecycle stages
SELECT 
    order_status,
    COUNT(DISTINCT order_id) AS orders_count
FROM orders
GROUP BY order_status
ORDER BY orders_count DESC;



-- 8. RFM Raw Metrics
-- Business Purpose: Prepare customer-level metrics for segmentation
SELECT 
    c.customer_unique_id,
    MAX(o.order_purchase_timestamp) AS last_purchase_date,
    COUNT(DISTINCT o.order_id) AS frequency,
    SUM(p.payment_value) AS monetary
FROM orders o
JOIN payments p ON o.order_id = p.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_unique_id;



-- 9. Rank Customers by Revenue (Window Function)
-- Business Purpose: Rank customers based on spending contribution
SELECT 
    c.customer_unique_id,
    SUM(p.payment_value) AS total_spend,
    RANK() OVER (ORDER BY SUM(p.payment_value) DESC) AS revenue_rank
FROM orders o
JOIN payments p ON o.order_id = p.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_unique_id;



-- 10. Month-over-Month Revenue Growth
-- Business Purpose: Measure growth trends and detect acceleration/decline
WITH monthly_revenue AS (
    SELECT 
        DATE_TRUNC('month', o.order_purchase_timestamp) AS order_month,
        SUM(p.payment_value) AS revenue
    FROM orders o
    JOIN payments p ON o.order_id = p.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY order_month
)

SELECT 
    order_month,
    revenue,
    LAG(revenue) OVER (ORDER BY order_month) AS prev_month_revenue,
    (revenue - LAG(revenue) OVER (ORDER BY order_month)) 
        / LAG(revenue) OVER (ORDER BY order_month) AS mom_growth
FROM monthly_revenue
ORDER BY order_month;