-- Q1: Delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS delivered_orders_16w FROM orders_clean;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked
SELECT city_clean,
       ROUND(SUM(gmv - COALESCE(refund_amount, 0)), 2) AS net_gmv
FROM orders_clean
WHERE since_launch = 1
GROUP BY city_clean
ORDER BY net_gmv DESC;

-- Q3: Share of orders since launch that are night orders (%)
SELECT ROUND(100.0 * AVG(CASE WHEN is_night = 1 THEN 1.0 ELSE 0.0 END), 2) AS night_order_share_pct
FROM orders_clean
WHERE since_launch = 1;

-- Q4: AOV (GMV) of night and day orders since launch
SELECT time_window, ROUND(AVG(gmv), 2) AS aov
FROM orders_clean
WHERE since_launch = 1
GROUP BY time_window;

-- Q5: On-time % for night and day orders since launch
SELECT time_window, ROUND(100.0 * AVG(on_time), 2) AS on_time_pct
FROM orders_clean
WHERE since_launch = 1
GROUP BY time_window;

-- Q8: Night repeat rate (customers with 2+ night orders since launch)
WITH cust_nights AS (
  SELECT customer_id, COUNT(*) AS night_cnt
  FROM orders_clean
  WHERE since_launch = 1 AND is_night = 1
  GROUP BY customer_id
)
SELECT ROUND(100.0 * SUM(CASE WHEN night_cnt >= 2 THEN 1.0 ELSE 0.0 END) * 100.0 / COUNT(*), 2) AS night_repeat_rate_pct
FROM cust_nights;

-- Q9: Refund rate (refunded GMV as % of GMV)
SELECT time_window,
       ROUND(100.0 * SUM(COALESCE(refund_amount, 0)) / NULLIF(SUM(gmv), 0), 2) AS refund_rate_pct
FROM orders_clean
WHERE since_launch = 1
GROUP BY time_window;
