-- Headline numbers used on the dashboard, all computed from the tables above.
WITH k AS (
    SELECT 'food_inflation_latest' AS metric,
           (SELECT month FROM v_cpi WHERE food_yoy_published IS NOT NULL ORDER BY month DESC LIMIT 1) AS as_of,
           (SELECT food_yoy_published FROM v_cpi WHERE food_yoy_published IS NOT NULL ORDER BY month DESC LIMIT 1) AS value
    UNION ALL
    SELECT 'food_inflation_peak',
           (SELECT month FROM v_cpi WHERE food_yoy_published IS NOT NULL ORDER BY food_yoy_published DESC LIMIT 1),
           (SELECT food_yoy_published FROM v_cpi WHERE food_yoy_published IS NOT NULL ORDER BY food_yoy_published DESC LIMIT 1)
    UNION ALL
    SELECT 'general_inflation_latest',
           (SELECT month FROM v_cpi WHERE general_yoy IS NOT NULL ORDER BY month DESC LIMIT 1),
           (SELECT general_yoy FROM v_cpi WHERE general_yoy IS NOT NULL ORDER BY month DESC LIMIT 1)
    UNION ALL
    SELECT 'food_cpi_cumulative_since_2022_01',
           (SELECT month FROM v_cpi ORDER BY month DESC LIMIT 1),
           ((SELECT food_index FROM v_cpi ORDER BY month DESC LIMIT 1) /
            (SELECT food_index FROM v_cpi WHERE month = '2022-01') - 1) * 100
    UNION ALL
    SELECT 'food_cpi_cumulative_since_2015_01',
           (SELECT month FROM v_cpi ORDER BY month DESC LIMIT 1),
           ((SELECT food_index FROM v_cpi ORDER BY month DESC LIMIT 1) /
            (SELECT food_index FROM v_cpi WHERE month = '2015-01') - 1) * 100
    UNION ALL
    SELECT 'basket_cost_latest_modern14',
           (SELECT month FROM v_basket_cost WHERE basket_id = 'modern14' ORDER BY month DESC LIMIT 1),
           (SELECT cost_egp FROM v_basket_cost WHERE basket_id = 'modern14' ORDER BY month DESC LIMIT 1)
    UNION ALL
    SELECT 'basket_cost_first_modern14',
           (SELECT month FROM v_basket_cost WHERE basket_id = 'modern14' ORDER BY month ASC LIMIT 1),
           (SELECT cost_egp FROM v_basket_cost WHERE basket_id = 'modern14' ORDER BY month ASC LIMIT 1)
    UNION ALL
    SELECT 'egp_per_usd_latest',
           (SELECT month FROM v_fx ORDER BY month DESC LIMIT 1),
           (SELECT egp_per_usd FROM v_fx ORDER BY month DESC LIMIT 1)
    UNION ALL
    SELECT 'egp_per_usd_2022_01', '2022-01',
           (SELECT egp_per_usd FROM v_fx WHERE month = '2022-01')
    UNION ALL
    SELECT 'egp_depreciation_since_2022_01',
           (SELECT month FROM v_fx ORDER BY month DESC LIMIT 1),
           ((SELECT egp_per_usd FROM v_fx ORDER BY month DESC LIMIT 1) /
            (SELECT egp_per_usd FROM v_fx WHERE month = '2022-01') - 1) * 100
    UNION ALL
    SELECT 'basket_yoy_latest_modern14',
           (SELECT month FROM v_basket_yoy WHERE basket_id = 'modern14' AND yoy IS NOT NULL ORDER BY month DESC LIMIT 1),
           (SELECT yoy FROM v_basket_yoy WHERE basket_id = 'modern14' AND yoy IS NOT NULL ORDER BY month DESC LIMIT 1)
)
SELECT metric, as_of, ROUND(value, 2) AS value FROM k;
