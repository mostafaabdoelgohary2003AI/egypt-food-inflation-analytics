# Egypt food inflation: 26 years of official CPI, a real retail basket, and the pound

A data analytics project on food prices in Egypt. Official monthly food inflation from
January 2000 to June 2026, a basket built from real retail prices for 14 staples, the
EGP/USD rate, and the questions that connect them: how fast did food get expensive, who
moved the index, when does produce get expensive on purpose, and how much of it follows
the pound.

Every number in the dashboard, the tables and the insights is produced by SQL that runs
over the raw files in `data/raw/`. Nothing is typed by hand, and the pipeline is short
enough to rerun end to end in under a minute.

**Built with Instinct's help.**

![Dashboard](docs/dashboard.png)

## What the data says

| Finding | Number |
| --- | --- |
| Peak food inflation in the published series | **73.6%** in September 2023 |
| Food inflation, latest published month (June 2026) | **5.39%**, against 14.33% general inflation |
| Food CPI rise since January 2022 | **+185%** (index 216.7 to 618.4) |
| Cost of one unit of each of 14 staples | **673.20 EGP** in March 2026, from 212.27 EGP in January 2021 (+217%) |
| Biggest single contributor to the latest annual basket rise | **Tomatoes**: +65.7% year on year, 63.5% of the weighted change |
| Basket index versus official food CPI | correlation **0.96** over 52 overlapping months |
| EGP per USD | **50.25** in July 2026, from 15.66 in January 2022 (+221%) |
| Depreciation pass-through | a 10% weaker pound comes with about **5.2 points** more food inflation in the same month (post-2022, r = 0.68); over 26 years the link peaks one month out (r = 0.65) |
| Seasonal swing in tomatoes | **+38%** above trend in October, **-23%** below it in January |

The long-form write-up with the query behind each claim is in [`reports/insights.md`](reports/insights.md).

## Data sources

All three files are pulled from HDX, which mirrors the original producers. `etl/download_data.py`
re-downloads them and records a SHA-256 for each in `data/raw/SOURCES.json`.

| File | What it is | Publisher | Link |
| --- | --- | --- | --- |
| `wfp_food_prices_egy.csv` | Monthly retail food prices, 38 commodities, EGP | WFP VAM (World Food Programme) | [Egypt - Food Prices](https://data.humdata.org/dataset/wfp-food-prices-for-egypt) |
| `faostat_cpi_egy.csv` | Monthly consumer price indices: food, general, food inflation | FAOSTAT (from CAPMAS releases) | [Egypt - FAOSTAT food prices](https://data.humdata.org/dataset/egy-faostat-food-prices) |
| `faostat_fx_egy.csv` | Monthly EGP per USD | FAOSTAT | [Egypt - FAOSTAT food prices](https://data.humdata.org/dataset/egy-faostat-food-prices) |

Retrieved 2026-12-26. Coverage after cleaning: CPI 2000-01 to 2026-06 (318 months, no gaps),
retail prices 2010-08 to 2026-10 (193 months, 38 commodities), FX 1970-01 to 2026-07.

## How it is built

```
data/raw/*.csv          three source files, checksummed
      |
etl/build_db.py         clean, reconcile, load  ->  data/processed/food_inflation.db
      |
sql/*.sql               views + 12 analytical queries (window functions, recursive CTE)
      |
analysis/run_queries.py runs every query, writes docs/data.json, reports/, CSV exports
      |
dashboard/              static HTML + Chart.js, reads data.json
```

Run it:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python etl/download_data.py      # refresh the raw files (needs internet)
python etl/build_db.py           # build the SQLite database
python analysis/run_queries.py   # run the SQL, write the dashboard payload
python -m http.server -d docs 8000   # then open http://localhost:8000
```

`make all` does the last three steps. The dashboard needs to be served over HTTP because it
fetches `data.json`; opening `index.html` from disk will not load the data. On GitHub it is
published straight from the `docs/` folder with Pages (branch `main`, folder `/docs`), so the live
site needs no build step.

## The SQL

The analysis lives in SQL, not in Python. `etl/build_db.py` only cleans and loads; every
number comes out of these files.

| File | Question it answers |
| --- | --- |
| `sql/00_schema.sql` | Views: cleaned prices, CPI with computed year-on-year, price lags, chain-linked basket index, basket cost, seasonal factors, FX |
| `sql/01_cpi_series.sql` | The monthly CPI record with both inflation rates |
| `sql/02_inflation_extremes.sql` | The twelve worst months for food and for all items |
| `sql/03_basket_index.sql` | Chain-linked equal-weighted basket index and its annual change |
| `sql/04_basket_cost.sql` | Cash cost of one unit of every basket item |
| `sql/05_commodity_latest.sql` | Latest price per commodity with 12- and 36-month change |
| `sql/06_contributions.sql` | Contribution of each item to the basket's annual change |
| `sql/07_seasonality.sql` | Ratio-to-moving-average seasonal factors |
| `sql/08_fx_passthrough.sql` | Correlation and slope between depreciation and food inflation, lags 0-12 |
| `sql/09_validation.sql` | How closely the retail basket tracks the official series |
| `sql/10_kpis.sql` | The headline numbers |
| `sql/11_fx_passthrough_2022.sql` | The same lag test on the post-float period only |
| `sql/12_episodes.sql` | Contiguous runs above 30% food inflation (gaps-and-islands) |

## Data decisions that matter

These are the places where the honest answer required a choice, all logged in
`data/processed/etl_checks.json`:

1. **Renamed commodities.** The WFP file switches "Wheat flour" to "Wheat flour (unpacked, 72%)"
   and "Eggs" to "Eggs (medium size)" in 2021. Prices are identical in the 22 overlapping months,
   so they are merged into one series each.
2. **Two market labels.** "National Average" runs to 2022-10 and "Cairo (national average)" starts
   in 2021-01. In the overlap they agree for 146 of 176 commodity-months. Where they disagree
   (lentils, tomatoes) the National Average series is repeating stale values, so the overlap keeps
   the Cairo row. Averaging the two would have mixed a live series with a frozen one.
3. **Gaps in 2026.** Several items stop being priced after March 2026. The basket index is
   chain-linked, so it only uses items priced in both the current and previous month, and it
   reports how many items it compared each month. The cash basket cost is published only for
   months where all 14 items are priced.
4. **Equal weights.** Egypt's household expenditure weights by commodity are not available in a
   citable machine-readable source, so the basket is equal-weighted. It is a cross-check on the
   official series, not a replacement.

## Limitations, stated plainly

- The retail file is a **national average**, not governorate or market level. No geographic claim
  is made anywhere in this project.
- 38 commodities, 14 with an unbroken record since 2021. This is not the full CPI basket.
- Basket weights are equal, so the index measures direction and rough magnitude, not the exact
  weight of food in a household budget.
- The WFP and CPI series come from different collection methods (market price collection versus
  household price surveys). The 0.96 correlation is reassuring, not proof that they measure the
  same basket.
- Correlation between the pound and food inflation is not causation. The lag test shows timing
  that fits import pass-through; it does not identify a causal channel.
- CPI flags are kept exactly as published by FAOSTAT (A, E, X) and are not reinterpreted.

## Repository layout

```
data/raw/           source CSVs and SOURCES.json (URLs, retrieval time, sha256)
data/processed/     SQLite database and ETL checks
etl/                download_data.py, build_db.py
sql/                schema views and the analytical queries
analysis/           run_queries.py (SQL runner, dashboard payload, insights writer)
dashboard/          index.html, style.css, app.js, data.json, vendored Chart.js, Poppins
reports/            insights.md, metrics.json, csv/ exports
docs/               the dashboard itself; GitHub Pages publishes this folder (branch main, folder /docs)
```

## الملخص بالعربي

مشروع تحليل بيانات عن تضخم أسعار الغذاء في مصر، كله بأرقام حقيقية من مصادر منشورة:

- مؤشر أسعار الغذاء الرسمي الشهري من يناير 2000 لحد يونيو 2026، من غير أي شهر ناقص.
- أعلى تضخم غذائي في السلسلة: **73.6%** في سبتمبر 2023.
- أسعار الغذاء أعلى بنحو **185%** من يناير 2022، وآخر شهر مسجل **5.39%** سنويًا.
- سلة 14 سلعة (وحدة من كل سلعة) كانت **212.27 جنيه** في يناير 2021 وبقت **673.20 جنيه** في مارس 2026.
- الدولار من **15.66** جنيه في يناير 2022 إلى **50.25** جنيه في يوليو 2026، وأقوى ارتباط مع تضخم الغذاء في نفس الشهر بعد 2022 (r = 0.68).
- الداشبورد بيقرأ من `data.json` اللي بيتولد من تشغيل SQL على الملفات الأصلية، مفيش رقم مكتوب بإيد.

## License

Code: MIT. Data: as published by WFP VAM (CC BY-IGO) and FAOSTAT (CC BY 4.0) via HDX.
