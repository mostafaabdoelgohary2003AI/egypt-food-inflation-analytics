-- EGP cost of one unit of every basket item, for months where the whole basket
-- is priced. This is a real cash number a shopper can check, not an index.
SELECT basket_id, month, ROUND(cost_egp, 2) AS cost_egp, items
FROM v_basket_cost
ORDER BY basket_id, month;
