USE superstore;

-- DROP TABLE IF EXISTS order_items;
-- DROP TABLE IF EXISTS orders;
-- DROP TABLE IF EXISTS products;
-- DROP TABLE IF EXISTS customers;

-- -- CREATING TABLE FOR CUSTOMERS
-- CREATE TABLE customers(
--     customer_id   VARCHAR(20)  NOT NULL,
--     customer_name VARCHAR(100) NOT NULL,
--     segment       VARCHAR(50)  NOT NULL,
--     region        VARCHAR(50)  NOT NULL,
--     country       VARCHAR(100) NOT NULL,
--     state         VARCHAR(100) NOT NULL,
--     city          VARCHAR(100) NOT NULL,
--     postal_code   VARCHAR(20)  NOT NULL,

--     PRIMARY KEY(customer_id)
-- );

-- -- CREATING TABLE FOR PRODUCTS
-- CREATE TABLE products(
--     product_id   VARCHAR(20)  NOT NULL,
--     product_name VARCHAR(255) NOT NULL,
--     category     VARCHAR(50)  NOT NULL,
--     sub_category VARCHAR(50)  NOT NULL,

--     PRIMARY KEY(product_id)
-- );

-- -- CREATING TABLE FOR ORDERS
-- CREATE TABLE orders(
--     order_id      VARCHAR(20) NOT NULL,
--     customer_id   VARCHAR(20) NOT NULL,
--     order_date    DATE        NOT NULL,
--     ship_date     DATE        NOT NULL,
--     ship_mode     VARCHAR(50) NOT NULL,
--     shipping_days INT         NOT NULL,

--     PRIMARY KEY(order_id),

--     CONSTRAINT fk_orders_customer
--         FOREIGN KEY(customer_id)
--         REFERENCES customers(customer_id)
--         ON DELETE RESTRICT
--         ON UPDATE CASCADE
-- );

-- -- CREATING TABLE FOR ORDER ITEMS
-- CREATE TABLE order_items(
--     order_item_id    INT           NOT NULL AUTO_INCREMENT,
--     order_id         VARCHAR(20)   NOT NULL,
--     product_id       VARCHAR(20)   NOT NULL,
--     sales            DECIMAL(10,4) NOT NULL,
--     quantity         INT           NOT NULL,
--     discount         DECIMAL(5,4)  NOT NULL,
--     profit           DECIMAL(10,4) NOT NULL,
--     profit_margin    DECIMAL(10,4) NOT NULL,
--     is_profitable    TINYINT(1)    NOT NULL,
--     is_high_discount TINYINT(1)    NOT NULL,

--     PRIMARY KEY(order_item_id),

--     CONSTRAINT fk_items_order
--         FOREIGN KEY(order_id)
--         REFERENCES orders(order_id)
--         ON DELETE CASCADE
--         ON UPDATE CASCADE,

--     CONSTRAINT fk_items_product
--         FOREIGN KEY(product_id)
--         REFERENCES products(product_id)
--         ON DELETE RESTRICT
--         ON UPDATE CASCADE
-- );

-- SHOW TABLES;

-- DESCRIBE customers;
-- DESCRIBE products;
-- DESCRIBE orders;
-- DESCRIBE order_items;


-- COUNTING ROWS PER TABLE
SELECT 'customers'   AS tbl, COUNT(*) AS row_count FROM customers  UNION ALL
SELECT 'products'    AS tbl, COUNT(*) AS row_count FROM products   UNION ALL
SELECT 'orders'      AS tbl, COUNT(*) AS row_count FROM orders     UNION ALL
SELECT 'order_items' AS tbl, COUNT(*) AS row_count FROM order_items;


-- CHECKING DATE RANGE OF ORDERS
SELECT
    MIN(order_date) AS earliest_order,
    MAX(order_date) AS latest_order,
    DATEDIFF(MAX(order_date), MIN(order_date)) AS days_span
FROM orders;

-- CONFIRM ORDER ITEMS WITHOUT VALID ORDER
SELECT COUNT(*) AS orphaned_items
FROM order_items oi
LEFT JOIN orders o ON oi.order_id = o.order_id
WHERE o.order_id IS NULL;

-- CONFIRM ORDER WITHOUT VALID ORDER

SELECT COUNT(*) AS orphaned_order
from orders o
LEFT JOIN customers c ON o.customer_id=c.customer_id
where c.customer_id IS NULL;

-- All ship modes and how many orders used each
SELECT 
    ship_mode,
    COUNT(*) AS total_orders
FROM orders
GROUP BY ship_mode
ORDER BY total_orders desc;

-- TOP 10 most expensive single line item
SELECT 
    oi.order_id,
    p.product_name,
    p.category,
    oi.sales,
    oi.profit
from order_items oi
JOIN products p ON oi.product_id=p.product_id
order BY oi.sales desc
limit 10;

-- LEAST MAKING PROFIT <0 SORTED BY WORST LOST

SELECT
    oi.order_id,
    p.product_name,
    p.category,
    oi.sales,
    oi.profit
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
WHERE oi.profit < 0
ORDER BY oi.profit ASC
limit 10;


-- ORDERS WITH >50% DISCOUNT
SELECT 
    oi.order_id,
    p.product_name,
    oi.discount,
    oi.sales,
    oi.profit
FROM order_items oi
join products p on oi.product_id=p.product_id
WHERE oi.is_high_discount =1
ORDER BY oi.discount DESC
LIMIT 10;


-- TOTAL SALES AND PROFIT BY CATEGORY
SELECT
    p.category,
    COUNT(oi.order_item_id) AS total_items,
    ROUND(sum(oi.sales),2) AS total_sales,
    ROUND(sum(oi.profit), 2) AS total_profit,
    ROUND(AVG(oi.profit_margin)*100,1) AS avg_margin_pct
FROM order_items oi
JOIN products p ON oi.product_id=p.product_id
GROUP BY p.category
ORDER BY total_sales desc;

-- SALES & PROFIT BY REGION
SELECT
    c.region,
    COUNT(oi.order_item_id) AS total_items,
    ROUND(SUM(oi.sales),2) AS  total_sales,
    ROUND(SUM(oi.profit),2) AS total_profit,
    ROUND(AVG(oi.profit)/SUM(oi.sales)*100, 1) AS avg_margin_pct
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN customers c on o.customer_id = c.customer_id
GROUP BY c.region
ORDER BY total_sales DESC;

-- TOP10 CUST BY TOTAL REVENUE

SELECT
    c.customer_name,
    c.segment,
    c.region,
    COUNT(DISTINCT o.order_id) as total_orders,
    ROUND(SUM(oi.sales),2) as total_sales,
    ROUND(sum(oi.profit), 2) as total_profit
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN customers c on o.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name, c.segment, c.region
ORDER BY total_sales DESC
LIMIT 10;


-- SUB-CATEGORY WITH NEGATIVE TOTAL PROFIT(HAVING FILTER GROUPS)
SELECT
    p.sub_category,
    ROUND(SUM(oi.sales), 2) as total_sales,
    ROUND(SUM(oi.profit), 2) as total_profit,
    count(*) as total_items
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.sub_category
HAVING total_profit <0
ORDER BY total_profit ASC;

-- MONTHLY SALES TREND
SELECT
    DATE_FORMAT(o.order_date, '%Y-%m') AS month,
    COUNT(DISTINCT o.order_id) AS orders,
    ROUND(sum(oi.sales), 2) AS total_sales,
    ROUND(SUM(oi.profit), 2) AS total_profit
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
GROUP BY month
ORDER BY month;


-- SUMMARY, JOINING 4 TABLES
SELECT
    o.order_id,
    o.order_date,
    o.ship_mode,
    c.customer_name,
    c.segment,
    c.city,
    c.state,
    p.product_name,
    p.category,
    oi.sales,
    oi.profit,
    oi.discount
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON oi.product_id = p.product_id
ORDER BY o.order_date DESC
LIMIT 10;

-- CUSTOMER WHO NEVER HAVE PLACED PROFITABLE ORDER
SELECT
    c.customer_name,
    c.segment,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.profit), 2) AS total_profit
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY c.customer_id, c.customer_name, c.segment
HAVING total_profit <0
ORDER BY total_profit ASC
LIMIT 10;

-- RANK PRODUCTS BY SALES WITHIN EACH CAT
SELECT
    p.category,
    p.sub_category,
    ROUND(SUM(oi.sales), 2) AS total_sales,
    RANK() OVER(
        PARTITION BY p.category
        ORDER BY SUM(oi.sales) DESC
    ) AS rank_in_category
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.category, p.sub_category
ORDER BY p.category, rank_in_category;


-- RUNNING TOTAL OF SALES BY MONTH
SELECT 
    DATE_FORMAT(o.order_date, '%Y-%m') AS month,
    ROUND(SUM(oi.sales), 2) AS monthly_sales,
    ROUND(SUM(SUM(oi.sales))OVER(
        ORDER BY DATE_FORMAT(o.order_date,  '%Y-%m')
    ), 2) AS running_total
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
GROUP BY month
ORDER BY month;


-- TOP CUSTOMER BY REGION USING RANK
SELECT * FROM(
    SELECT
        c.region,
        c.customer_name,
        ROUND(SUM(oi.sales), 2) as total_sales,
        RANK() OVER(
            PARTITION BY c.region
            ORDER BY SUM(oi.sales) DESC
        ) AS region_rank
    FROM order_items oi
    JOIN orders o ON oi.order_id = o.order_id
    JOIN customers c ON o.customer_id = c.customer_id
    GROUP BY c.region, c.customer_id, c.customer_name
) ranked
where region_rank = 1;


-- DISCOUNT IMPANT - AVG PROFIT AT EACH DISCOUNT LEVEL
SELECT 
    CONCAT(ROUND(discount*100), '%') AS discount_level,
    COUNT(*) as num_items,
    ROUND(AVG(sales), 2) AS avg_sales,
    ROUND(AVG(profit), 2) AS avg_profit,
    ROUND(AVG(profit_margin)*100, 1) AS avg_margin_pct
FROM order_items
GROUP BY discount
ORDER BY discount

-- SHIPPING SPEED ANALYST - AVG PROFIT BY SHIP MODE
SELECT 
    o.ship_mode,
    ROUND(AVG(o.shipping_days), 1) AS avg_shipping_days,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.sales), 2) AS total_sales,
    ROUND(AVG(oi.profit), 2) as avg_profit_per_item
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
GROUP BY o.ship_mode
ORDER BY avg_shipping_days;

-- SEGMENT PERFORMANCE SUMMARY
SELECT
    c.segment,
    COUNT(DISTINCT c.customer_id) AS total_customer,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.sales), 2) AS total_sales,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND(AVG(oi.profit_margin)*100, 1) AS avg_margin_pct
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.segment
ORDER BY total_sales DESC;

-- MOST PROFITABLE PRODUCT IN EACH CATEGORY
SELECT * FROM(
    SELECT
        p.category,
        p.product_name,
        ROUND(SUM(oi.profit), 2) as total_profit,
        ROUND(SUM(oi.sales), 2) as total_sales,
        RANK() OVER(
            PARTITION BY p.category
            ORDER BY SUM(oi.profit) DESC
        ) AS profit_rank
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    GROUP BY p.category, p.product_id, p.product_name
) ranked
WHERE profit_rank = 1;