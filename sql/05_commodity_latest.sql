-- Latest price per commodity with 12-month and 36-month change, plus how many
-- months of history the series has.
SELECT v.commodity,
       v.display_name,
       v.unit,
       v.category,
       MAX(v.month)                                            AS latest_month,
       ROUND(MAX(CASE WHEN v.month = l.latest THEN v.price_egp END), 2) AS latest_price_egp,
       ROUND(MAX(CASE WHEN v.month = l.latest THEN
             (v.price_egp / v.price_12m_ago - 1) * 100 END), 2)  AS yoy_pct,
       ROUND(MAX(CASE WHEN v.month = l.latest THEN
             (v.price_egp / v.price_36m_ago - 1) * 100 END), 2)  AS change_3y_pct,
       COUNT(*)                                                AS months_of_history
FROM v_prices_yoy v
JOIN (SELECT commodity, MAX(month) AS latest FROM v_prices GROUP BY commodity) l
  ON l.commodity = v.commodity
GROUP BY v.commodity, v.display_name, v.unit, v.category
ORDER BY yoy_pct DESC;
