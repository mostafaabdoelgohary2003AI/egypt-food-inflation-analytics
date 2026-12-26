-- Does the retail basket track the official series? Correlation and average gap
-- between the basket's 12-month change and published food inflation.
WITH j AS (
    SELECT b.basket_id,
           b.month,
           b.yoy                 AS basket_yoy,
           c.food_yoy_published  AS official_yoy
    FROM v_basket_yoy b
    JOIN v_cpi c ON c.month = b.month
    WHERE b.yoy IS NOT NULL AND c.food_yoy_published IS NOT NULL
)
SELECT basket_id,
       COUNT(*)          AS months,
       MIN(month)        AS first_month,
       MAX(month)        AS last_month,
       ROUND((COUNT(*) * SUM(basket_yoy * official_yoy) - SUM(basket_yoy) * SUM(official_yoy)) /
             (SQRT(COUNT(*) * SUM(basket_yoy * basket_yoy) - SUM(basket_yoy) * SUM(basket_yoy)) *
              SQRT(COUNT(*) * SUM(official_yoy * official_yoy) - SUM(official_yoy) * SUM(official_yoy))), 3) AS correlation,
       ROUND(AVG(ABS(basket_yoy - official_yoy)), 2) AS mean_abs_difference_pp,
       ROUND(AVG(basket_yoy - official_yoy), 2)      AS mean_difference_pp
FROM j
GROUP BY basket_id;
