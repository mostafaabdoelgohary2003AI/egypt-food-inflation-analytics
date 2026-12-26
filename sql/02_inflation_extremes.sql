-- The twelve months with the highest published food inflation and with the
-- highest general inflation, so shock episodes are named from the data.
WITH ranked AS (
    SELECT 'food' AS series, month, food_yoy_published AS yoy,
           ROW_NUMBER() OVER (ORDER BY food_yoy_published DESC) AS rn
    FROM v_cpi WHERE food_yoy_published IS NOT NULL
    UNION ALL
    SELECT 'general', month, general_yoy,
           ROW_NUMBER() OVER (ORDER BY general_yoy DESC)
    FROM v_cpi WHERE general_yoy IS NOT NULL
)
SELECT series, month, ROUND(yoy, 2) AS yoy
FROM ranked WHERE rn <= 12
ORDER BY series, rn;
