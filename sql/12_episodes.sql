-- Contiguous runs of months where published food inflation stayed above 30%,
-- so shock episodes are defined by the data rather than by memory.
WITH cal AS (
    SELECT month,
           CAST(strftime('%Y', month || '-01') AS INTEGER) * 12
         + CAST(strftime('%m', month || '-01') AS INTEGER) AS mi,
           food_yoy_published AS yoy
    FROM v_cpi
    WHERE food_yoy_published IS NOT NULL
),
hot AS (
    SELECT month, mi, yoy,
           mi - ROW_NUMBER() OVER (ORDER BY mi) AS grp
    FROM cal
    WHERE yoy > 30
)
SELECT MIN(month)      AS start_month,
       MAX(month)      AS end_month,
       COUNT(*)        AS months_above_30,
       ROUND(MAX(yoy), 2) AS peak_yoy,
       (SELECT h2.month FROM hot h2
         WHERE h2.grp = hot.grp ORDER BY h2.yoy DESC LIMIT 1) AS peak_month
FROM hot
GROUP BY grp
ORDER BY start_month;
