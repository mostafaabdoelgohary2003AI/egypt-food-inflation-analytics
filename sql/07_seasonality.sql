-- Ratio-to-moving-average seasonal factors. 1.00 = a normal month for that
-- commodity, 1.15 = 15% above its own 12-month trend. Only series with at
-- least four usable years are returned, because one year proves nothing.
SELECT s.commodity,
       m.display_name,
       s.month_num,
       s.years,
       ROUND(s.seasonal_factor, 4) AS seasonal_factor
FROM v_seasonal s
JOIN commodity_meta m ON m.commodity = s.commodity
WHERE s.years >= 4
ORDER BY s.commodity, s.month_num;
