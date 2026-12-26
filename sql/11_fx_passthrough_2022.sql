-- Same lag test restricted to the post-float period, where the pound moved most.
WITH cal AS (
    SELECT month,
           CAST(strftime('%Y', month || '-01') AS INTEGER) * 12
         + CAST(strftime('%m', month || '-01') AS INTEGER) AS mi
    FROM v_cpi WHERE month >= '2022-01'
),
x AS (
    SELECT cal.mi, f.fx_yoy AS fx
    FROM v_fx f JOIN cal ON cal.month = f.month
    WHERE f.fx_yoy IS NOT NULL
),
y AS (
    SELECT cal.mi, c.food_yoy_computed AS food
    FROM v_cpi c JOIN cal ON cal.month = c.month
    WHERE c.food_yoy_computed IS NOT NULL
),
lags(lag) AS (VALUES (0),(1),(2),(3),(4),(5),(6)),
pairs AS (
    SELECT lags.lag, x.fx, y.food
    FROM lags JOIN y ON 1 = 1 JOIN x ON x.mi = y.mi - lags.lag
)
SELECT lag,
       COUNT(*) AS n,
       ROUND((COUNT(*) * SUM(fx * food) - SUM(fx) * SUM(food)) /
             (SQRT(COUNT(*) * SUM(fx * fx) - SUM(fx) * SUM(fx)) *
              SQRT(COUNT(*) * SUM(food * food) - SUM(food) * SUM(food))), 3) AS correlation,
       ROUND((COUNT(*) * SUM(fx * food) - SUM(fx) * SUM(food)) /
             (COUNT(*) * SUM(fx * fx) - SUM(fx) * SUM(fx)), 3) AS slope
FROM pairs
GROUP BY lag
ORDER BY lag;
