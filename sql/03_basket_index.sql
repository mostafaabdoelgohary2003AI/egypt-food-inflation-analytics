-- Chain-linked equal-weighted basket index (base = first month of each basket).
-- items_compared shows how many basket items had a price in both months.
SELECT basket_id, month, ROUND(index_value, 2) AS index_value, items_compared,
       ROUND(yoy, 2) AS yoy
FROM v_basket_yoy
ORDER BY basket_id, month;
