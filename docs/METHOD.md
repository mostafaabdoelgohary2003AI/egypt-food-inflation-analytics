# Method

## Pipeline

1. `etl/download_data.py` downloads three CSVs from HDX and records the URL, retrieval time,
   byte size and SHA-256 of each in `data/raw/SOURCES.json`.
2. `etl/build_db.py` cleans them and writes `data/processed/food_inflation.db` with four tables
   (`prices`, `cpi`, `fx`, `baskets`, `commodity_meta`, `sources`) and writes
   `data/processed/etl_checks.json` with every reconciliation it performed.
3. `sql/00_schema.sql` creates the analytical views.
4. `sql/01_*.sql` to `sql/12_*.sql` hold the analysis.
5. `analysis/run_queries.py` executes each file, writes `docs/data.json`, `reports/insights.md`,
   `reports/metrics.json` and CSV exports.

## Cleaning rules

**Commodity names.** The WFP file renames two commodities in 2021. The overlap months show
identical prices, so `Wheat flour (unpacked, 72%)` is merged into `Wheat flour` and
`Eggs (medium size)` into `Eggs`. Unit labels `Unit` and `1 piece` are both the egg piece.

**Market labels.** `National Average` (2010-08 to 2022-10) and `Cairo (national average)`
(2021-01 to 2026-10) overlap for 176 commodity-months. In 146 of them the prices are identical,
which says the two labels describe the same national series. In the 30 where they differ
(22 lentils, 8 tomatoes) the National Average values repeat from month to month, which is what a
frozen series looks like, while the Cairo values move. The overlap keeps the Cairo row and drops
the other, and `etl_checks.json` records the maximum difference (9.02 EGP/kg, lentils, May 2021).

**CPI.** Three published items are used: food index (2015 = 100), general index (2015 = 100) and
published food price inflation. The coverage is unbroken from 2000-01 to 2026-06. The computed
year-on-year change from the index is kept next to the published inflation rate as a cross-check;
they agree to two decimals.

**FX.** FAOSTAT publishes both annual and monthly values in the same file; only `Months Code`
7001-7012 rows are used.

## Index construction

**Basket index (chain-linked, equal-weighted geometric mean).** For each month and each basket:

```
g(t) = exp( mean over items i of ln( p_i(t) / p_i(t-1) ) )      (items priced in both months)
I(t) = I(t-1) * g(t),   I(first month) = 100
```

Only items priced in both consecutive months enter that month's return, so a commodity leaving
the source does not create a fake jump. A month is published only when at least six items were
compared, and `items_compared` is shown on the dashboard. Two baskets are defined:
`long6` (fava beans, lentils, pasta, rice, sugar, tomatoes, from 2011-01) and `modern14`
(the 14 items with an unbroken record from 2021-01).

**Basket cost.** For months where all 14 items are priced, the sum of one unit of each item as
sold: 1 kg, 1 litre, one 800 g oil bottle, one 8-piece cheese pack, one egg. This is a cash number
a shopper can check, not a household basket.

**Seasonal factors.** Ratio to a centred 12-month moving average matched on calendar months
(10 of 12 months required inside the window), then averaged by calendar month. Factors are
reported only for commodities with four or more usable years.

## Statistical checks

**Validation.** The basket's 12-month change is correlated with published food inflation over
the overlapping months. `modern14`: r = 0.964, mean absolute difference 5.08 percentage points,
mean bias +0.48 points over 52 months (2022-01 to 2026-06). `long6`: r = 0.847 over 165 months.

**Pass-through.** With x = 12-month change in EGP per USD lagged by k months and y = food
inflation, correlation and slope are computed for k = 0..12. Post-2022 the maximum is at k = 1
(r = 0.648, slope 0.34 points per 1% of depreciation). Correlation is not causation; the test
only shows that the timing is consistent with import costs reaching shelves with a short lag.

## Reproducing

```
python etl/download_data.py && python etl/build_db.py && python analysis/run_queries.py
```

The SQLite file is not committed (it is rebuilt from the raw CSVs), but the raw CSVs and their
checksums are, so the numbers in the dashboard can be reproduced byte for byte.
