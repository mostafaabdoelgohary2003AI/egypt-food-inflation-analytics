# What the data says

Generated from the SQL pipeline on 2026-12-26. Every number below is produced by the
query named under each heading; nothing is typed by hand.

## 1. Food inflation peaked at 73.6% in September 2023

The published monthly food price index for Egypt has not moved faster than that in the 318 months on record. The run above 30% year on year started in December 2022 and lasted 19 months, ending in June 2024. The earlier 2016 float shows up as a separate, smaller episode.

*Query: `sql/02_inflation_extremes.sql, sql/12_episodes.sql`*

## 2. Prices are 185% above January 2022

Not annualised, not smoothed: the food CPI index went from its January 2022 level to 618.4 in June 2026. A household that spent 1,000 EGP a month on food in January 2022 needed roughly 2,854 EGP for the same basket in June 2026. The index is 570% above January 2015.

*Query: `sql/10_kpis.sql`*

## 3. Food is no longer the fastest-rising part of the index

In June 2026 food inflation was 5.39% while general inflation was 14.33%. Food ran above general inflation for 39 straight months and crossed back below it in November 2024. That reversal is the story of 2025-2026: the pressure moved out of the food basket.

*Query: `sql/01_cpi_series.sql`*

## 4. The 14-item basket costs 673 EGP, up from 212 EGP in January 2021

One unit of each item (1 kg, 1 litre, one 800 g oil bottle, one 8-piece cheese pack, one egg) cost 212.27 EGP in January 2021 and 673.20 EGP in March 2026, the last month where every item is priced: 217% more for the same list. The basket index, which keeps tracking items that are still priced, was 12.4% higher year on year in October 2026.

*Query: `sql/04_basket_cost.sql, sql/03_basket_index.sql`*

## 5. One vegetable explains 63% of the basket's latest annual rise

In October 2026 tomatoes cost 21.70 EGP/kg against 13.10 a year earlier (65.7%), which alone accounts for 63.5 of the basket's weighted change. The other direction matters too: eggs fell 17.0% and pulled 16.4 points out of the index. A single fresh item can dominate a month, which is why the basket index and the official index are reported side by side.

*Query: `sql/06_contributions.sql`*

## 6. The retail basket tracks official food inflation at r = 0.96

Over 52 overlapping months (2022-01 to 2026-06) the basket's 12-month change and the published series move together, with a mean absolute gap of 5.1 percentage points and a mean bias of 0.5 points. The basket is more volatile because it is 14 items, several of them fresh produce; it is a check on the official series, not a replacement.

*Query: `sql/09_validation.sql`*

## 7. A 10% weaker pound comes with about 5.2 points more food inflation in the same month

Across the post-2022 float the correlation between the 12-month change in EGP per USD and food inflation is 0.68 with no lag at all (n = 54 months) and a slope of 0.52 points per 1% of depreciation. Over the full 26 years the link is weaker and peaks one month out (r = 0.65, slope 0.34), which is the pattern you would expect if import costs reach shelves with a short delay. The pound went from 15.66 EGP/USD in January 2022 to 50.25 in July 2026. Correlation is not causation, and nothing here separates the pound from the other shocks of those years.

*Query: `sql/11_fx_passthrough_2022.sql, sql/08_fx_passthrough.sql`*

## 8. Tomatoes run 38% above trend in October and 23% below it in January

Seasonal factors come from each commodity's own 12-month moving average over 16 years. Tomatoes peak in October (1.38x trend) and bottom in January (0.77x). Potatoes and red onions show the same winter-low, autumn-high shape. A month of high food inflation is often a vegetable month, not a policy month.

*Query: `sql/07_seasonality.sql`*

## Sources

- Egypt - Food Prices (WFP VAM retail prices, national average). World Food Programme Vulnerability Analysis and Mapping (WFP VAM), via HDX. Retrieved 2026-12-26 from https://data.humdata.org/dataset/wfp-food-prices-for-egypt (sha256 `547fabeee30ddd37...`).
- Egypt - Consumer price indices, monthly (food, general, food price inflation). FAOSTAT consumer price indices, via HDX. Retrieved 2026-12-26 from https://data.humdata.org/dataset/egy-faostat-food-prices (sha256 `d32e702c879099f7...`).
- Egypt - Exchange rate, EGP per USD, monthly. FAOSTAT exchange rates, via HDX. Retrieved 2026-12-26 from https://data.humdata.org/dataset/egy-faostat-food-prices (sha256 `09ad1756bdb9e9be...`).