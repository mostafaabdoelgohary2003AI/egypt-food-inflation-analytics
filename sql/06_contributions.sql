-- Where the modern basket's latest year-on-year change comes from.
-- contribution_share = weight x item inflation / sum(weight x item inflation).
WITH latest AS (
    SELECT MAX(month) AS month
    FROM v_basket_yoy
    WHERE basket_id = 'modern14' AND yoy IS NOT NULL
),
w AS (SELECT commodity, weight FROM baskets WHERE basket_id = 'modern14'),
items AS (
    SELECT w.commodity,
           v.display_name,
           v.unit,
           w.weight,
           v.price_egp,
           v.price_12m_ago,
           (v.price_egp / v.price_12m_ago - 1) * 100 AS yoy
    FROM w
    JOIN v_prices_yoy v ON v.commodity = w.commodity
    JOIN latest l ON l.month = v.month
    WHERE v.price_12m_ago IS NOT NULL
)
SELECT (SELECT month FROM latest)                       AS month,
       commodity,
       display_name,
       unit,
       ROUND(price_egp, 2)                              AS price_egp,
       ROUND(price_12m_ago, 2)                          AS price_12m_ago,
       ROUND(yoy, 2)                                    AS yoy,
       ROUND(weight * 100, 2)                           AS weight_pct,
       ROUND(weight * yoy / (SELECT SUM(weight * yoy) FROM items) * 100, 2) AS contribution_share_pct
FROM items
ORDER BY contribution_share_pct DESC;
