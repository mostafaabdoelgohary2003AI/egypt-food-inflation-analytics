-- Official monthly CPI: food index, general index, and both year-on-year rates.
-- Source: FAOSTAT consumer price indices for Egypt (built on CAPMAS releases).
SELECT month,
       ROUND(food_index, 3)               AS food_index,
       ROUND(general_index, 3)            AS general_index,
       ROUND(food_yoy_published, 2)       AS food_yoy_published,
       ROUND(food_yoy_computed, 2)        AS food_yoy_computed,
       ROUND(general_yoy, 2)              AS general_yoy,
       ROUND(food_relative_to_general, 2) AS food_relative_to_general
FROM v_cpi
ORDER BY month;
