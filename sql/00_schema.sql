-- Analytics views over the cleaned tables. Everything downstream reads these.
DROP VIEW IF EXISTS v_prices;
CREATE VIEW v_prices AS
SELECT p.month,
       p.commodity,
       m.display_name,
       p.unit,
       p.category,
       p.price_egp
FROM prices p
JOIN commodity_meta m ON m.commodity = p.commodity;

DROP VIEW IF EXISTS v_cpi;
CREATE VIEW v_cpi AS
SELECT month,
       food_index,
       general_index,
       food_inflation_yoy                                   AS food_yoy_published,
       (food_index / LAG(food_index, 12) OVER (ORDER BY month) - 1) * 100 AS food_yoy_computed,
       (general_index / LAG(general_index, 12) OVER (ORDER BY month) - 1) * 100 AS general_yoy,
       (food_index / general_index) * 100                   AS food_relative_to_general,
       food_index_flag,
       general_index_flag
FROM cpi;

DROP VIEW IF EXISTS v_prices_yoy;
CREATE VIEW v_prices_yoy AS
SELECT month,
       commodity,
       display_name,
       unit,
       category,
       price_egp,
       LAG(price_egp, 1)  OVER (PARTITION BY commodity ORDER BY month) AS price_1m_ago,
       LAG(price_egp, 12) OVER (PARTITION BY commodity ORDER BY month) AS price_12m_ago,
       LAG(price_egp, 36) OVER (PARTITION BY commodity ORDER BY month) AS price_36m_ago
FROM v_prices;

-- Month-over-month geometric return of each basket. Only items priced in both
-- the current and the previous month enter that month's return, so a commodity
-- dropping out of the source does not break the index.
DROP VIEW IF EXISTS v_basket_step;
CREATE VIEW v_basket_step AS
SELECT b.basket_id,
       cur.month,
       COUNT(*)                                        AS items_compared,
       EXP(AVG(LN(cur.price_egp / prev.price_egp)))    AS step_return
FROM baskets b
JOIN v_prices cur
  ON cur.commodity = b.commodity AND cur.month >= b.start_month
JOIN v_prices prev
  ON prev.commodity = b.commodity
 AND prev.month = strftime('%Y-%m', date(cur.month || '-01', '-1 month'))
GROUP BY b.basket_id, cur.month
HAVING COUNT(*) >= 6;

DROP VIEW IF EXISTS v_basket_index;
CREATE VIEW v_basket_index AS
WITH RECURSIVE steps AS (
    SELECT basket_id, month, step_return, items_compared,
           ROW_NUMBER() OVER (PARTITION BY basket_id ORDER BY month) AS rn
    FROM v_basket_step
),
chained AS (
    SELECT basket_id, month, 100.0 AS index_value, items_compared, rn
    FROM steps WHERE rn = 1
    UNION ALL
    SELECT c.basket_id, s.month, c.index_value * s.step_return, s.items_compared, s.rn
    FROM chained c
    JOIN steps s ON s.basket_id = c.basket_id AND s.rn = c.rn + 1
)
SELECT basket_id, month, index_value, items_compared FROM chained;

DROP VIEW IF EXISTS v_basket_yoy;
CREATE VIEW v_basket_yoy AS
SELECT basket_id,
       month,
       index_value,
       items_compared,
       (index_value / LAG(index_value, 12) OVER (PARTITION BY basket_id ORDER BY month) - 1) * 100 AS yoy
FROM v_basket_index;

-- Cost of buying one unit of every item in the basket (1 kg, 1 L, 1 bottle,
-- 1 pack as sold). Only months where every item is priced are kept.
DROP VIEW IF EXISTS v_basket_cost;
CREATE VIEW v_basket_cost AS
SELECT b.basket_id,
       p.month,
       SUM(p.price_egp) AS cost_egp,
       COUNT(*)         AS items
FROM baskets b
JOIN v_prices p ON p.commodity = b.commodity AND p.month >= b.start_month
GROUP BY b.basket_id, p.month
HAVING COUNT(*) = (SELECT COUNT(*) FROM baskets b2 WHERE b2.basket_id = b.basket_id);

-- Ratio-to-centred-moving-average seasonal factors. The moving average is
-- matched on calendar months rather than row counts, so a series with a few
-- missing months still yields a usable factor; windows need 10 of 12 months.
DROP VIEW IF EXISTS v_seasonal;
CREATE VIEW v_seasonal AS
WITH ma AS (
    SELECT p2.commodity,
           p2.month,
           AVG(p3.price_egp) AS centred_ma,
           COUNT(*)          AS window_n
    FROM v_prices p2
    JOIN v_prices p3
      ON p3.commodity = p2.commodity
     AND p3.month BETWEEN strftime('%Y-%m', date(p2.month || '-01', '-6 months'))
                      AND strftime('%Y-%m', date(p2.month || '-01', '+5 months'))
    GROUP BY p2.commodity, p2.month
    HAVING COUNT(*) >= 10
)
SELECT p.commodity,
       CAST(strftime('%m', p.month || '-01') AS INTEGER) AS month_num,
       COUNT(*)                       AS years,
       AVG(p.price_egp / ma.centred_ma) AS seasonal_factor
FROM v_prices p
JOIN ma ON ma.commodity = p.commodity AND ma.month = p.month
GROUP BY p.commodity, month_num;

DROP VIEW IF EXISTS v_fx;
CREATE VIEW v_fx AS
SELECT month,
       egp_per_usd,
       (egp_per_usd / LAG(egp_per_usd, 12) OVER (ORDER BY month) - 1) * 100 AS fx_yoy
FROM fx;
