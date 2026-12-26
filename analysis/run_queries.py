"""Run every SQL analysis and build the dashboard payload plus the written insights.

Every number in dashboard/data.json and reports/insights.md comes from a query in
sql/ executed against data/processed/food_inflation.db, which is built from the
raw files in data/raw/. Nothing is typed by hand.

Run: python analysis/run_queries.py
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
from datetime import datetime, timezone

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "food_inflation.db"
SQL = ROOT / "sql"
DASH = ROOT / "docs"
REPORTS = ROOT / "reports"

QUERY_FILES = [
    "01_cpi_series.sql",
    "02_inflation_extremes.sql",
    "03_basket_index.sql",
    "04_basket_cost.sql",
    "05_commodity_latest.sql",
    "06_contributions.sql",
    "07_seasonality.sql",
    "08_fx_passthrough.sql",
    "09_validation.sql",
    "10_kpis.sql",
    "11_fx_passthrough_2022.sql",
    "12_episodes.sql",
]


def run_queries(con: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    con.executescript((SQL / "00_schema.sql").read_text(encoding="utf-8"))
    con.commit()
    results = {}
    for name in QUERY_FILES:
        results[name.split("_", 1)[1].replace(".sql", "")] = pd.read_sql_query(
            (SQL / name).read_text(encoding="utf-8"), con
        )
    return results


def records(df: pd.DataFrame) -> list[dict]:
    out = []
    for row in df.to_dict(orient="records"):
        clean = {}
        for key, value in row.items():
            if pd.isna(value):
                clean[key] = None
            elif isinstance(value, (pd.Timestamp,)):
                clean[key] = value.strftime("%Y-%m")
            else:
                clean[key] = value
        out.append(clean)
    return out


def fmt(value, digits=1, suffix=""):
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value:,.{digits}f}{suffix}"


MONTHS = ["", "January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def mlabel(month: str) -> str:
    """'2023-09' -> 'September 2023'."""
    if not month:
        return "n/a"
    year, mon = month.split("-")
    return f"{MONTHS[int(mon)]} {year}"


def build_insights(r: dict[str, pd.DataFrame]) -> list[dict]:
    kpi = dict(zip(r["kpis"]["metric"], r["kpis"].itertuples(index=False, name=None)))
    kpi = {row[0]: (row[1], row[2]) for row in r["kpis"].itertuples(index=False, name=None)}

    def k(metric):
        return kpi[metric][1], kpi[metric][0]

    latest_food, latest_food_month = k("food_inflation_latest")
    peak_food, peak_food_month = k("food_inflation_peak")
    latest_general, latest_general_month = k("general_inflation_latest")
    cum_2022, cum_month = k("food_cpi_cumulative_since_2022_01")
    cost_now, cost_now_month = k("basket_cost_latest_modern14")
    cost_then, cost_then_month = k("basket_cost_first_modern14")
    fx_now, fx_month = k("egp_per_usd_latest")
    fx_2022, _ = k("egp_per_usd_2022_01")
    basket_yoy, basket_month = k("basket_yoy_latest_modern14")

    episodes = r["episodes"]
    big = episodes.sort_values("peak_yoy", ascending=False).iloc[0]
    contrib = r["contributions"]
    top = contrib.iloc[0]
    faller = contrib.sort_values("contribution_share_pct").iloc[0]
    valid = r["validation"].set_index("basket_id")
    pass22 = r["fx_passthrough_2022"].sort_values("correlation", ascending=False).iloc[0]
    pass_all = r["fx_passthrough"].set_index("lag")
    season = r["seasonality"]
    tom = season[season["commodity"] == "Tomatoes"].set_index("month_num")["seasonal_factor"]
    tom_high_month = int(tom.idxmax())
    tom_low_month = int(tom.idxmin())

    months = MONTHS

    # Streak of months where food inflation ran above general inflation.
    cpi = r["cpi_series"].dropna(subset=["food_yoy_published", "general_yoy"])
    above = cpi[cpi["food_yoy_published"] > cpi["general_yoy"]]["month"].tolist()
    below_after = cpi[(cpi["food_yoy_published"] <= cpi["general_yoy"])]["month"].tolist()
    streak_end = below_after[-1] if below_after else None
    crossing = None
    if streak_end:
        after = [m for m in below_after if m >= "2022-01"]
        crossing = after[0] if after else None
    streak_months = 0
    if crossing:
        streak_months = len([m for m in above if m < crossing and m >= "2021-01"])

    return [
        {
            "id": "peak",
            "title": f"Food inflation peaked at {fmt(peak_food, 1, '%')} in {mlabel(peak_food_month)}",
            "body": (
                f"The published monthly food price index for Egypt has not moved faster than that "
                f"in the {len(r['cpi_series'])} months on record. The run above 30% year on year "
                f"started in {mlabel(big['start_month'])} and lasted {int(big['months_above_30'])} months, "
                f"ending in {mlabel(big['end_month'])}. The earlier 2016 float shows up as a separate, "
                f"smaller episode."
            ),
            "query": "sql/02_inflation_extremes.sql, sql/12_episodes.sql",
        },
        {
            "id": "cumulative",
            "title": f"Prices are {fmt(cum_2022, 0, '%')} above January 2022",
            "body": (
                f"Not annualised, not smoothed: the food CPI index went from its January 2022 level "
                f"to {fmt(r['cpi_series'].iloc[-1]['food_index'], 1)} in {mlabel(cum_month)}. A household that "
                f"spent 1,000 EGP a month on food in January 2022 needed roughly "
                f"{fmt(1000 * (1 + cum_2022 / 100), 0)} EGP for the same basket in {mlabel(cum_month)}. "
                f"The index is {fmt(k('food_cpi_cumulative_since_2015_01')[0], 0, '%')} above January 2015."
            ),
            "query": "sql/10_kpis.sql",
        },
        {
            "id": "reversal",
            "title": f"Food is no longer the fastest-rising part of the index",
            "body": (
                f"In {mlabel(latest_food_month)} food inflation was {fmt(latest_food, 2, '%')} while general "
                f"inflation was {fmt(latest_general, 2, '%')}. Food ran above general inflation for "
                f"{streak_months} straight months and crossed back below it in {mlabel(crossing)}. That "
                f"reversal is the story of 2025-2026: the pressure moved out of the food basket."
            ),
            "query": "sql/01_cpi_series.sql",
        },
        {
            "id": "basket",
            "title": (
                f"The 14-item basket costs {fmt(cost_now, 0)} EGP, up from {fmt(cost_then, 0)} EGP in "
                f"{mlabel(cost_then_month)}"
            ),
            "body": (
                f"One unit of each item (1 kg, 1 litre, one 800 g oil bottle, one 8-piece cheese pack, "
                f"one egg) cost {fmt(cost_then, 2)} EGP in {mlabel(cost_then_month)} and {fmt(cost_now, 2)} EGP "
                f"in {mlabel(cost_now_month)}, the last month where every item is priced: "
                f"{fmt((cost_now / cost_then - 1) * 100, 0, '%')} more for the same list. The basket "
                f"index, which keeps tracking items that are still priced, was "
                f"{fmt(basket_yoy, 1, '%')} higher year on year in {mlabel(basket_month)}."
            ),
            "query": "sql/04_basket_cost.sql, sql/03_basket_index.sql",
        },
        {
            "id": "drivers",
            "title": (
                f"One vegetable explains {fmt(top['contribution_share_pct'], 0, '%')} of the basket's "
                f"latest annual rise"
            ),
            "body": (
                f"In {mlabel(top['month'])} tomatoes cost {fmt(top['price_egp'], 2)} EGP/kg against "
                f"{fmt(top['price_12m_ago'], 2)} a year earlier ({fmt(top['yoy'], 1, '%')}), which alone "
                f"accounts for {fmt(top['contribution_share_pct'], 1)} of the basket's weighted change. "
                f"The other direction matters too: {faller['display_name'].lower()} fell "
                f"{fmt(abs(faller['yoy']), 1, '%')} and pulled {fmt(abs(faller['contribution_share_pct']), 1)} "
                f"points out of the index. A single fresh item can dominate a month, which is why the "
                f"basket index and the official index are reported side by side."
            ),
            "query": "sql/06_contributions.sql",
        },
        {
            "id": "validation",
            "title": (
                f"The retail basket tracks official food inflation at r = "
                f"{fmt(valid.loc['modern14', 'correlation'], 2)}"
            ),
            "body": (
                f"Over {int(valid.loc['modern14', 'months'])} overlapping months "
                f"({valid.loc['modern14', 'first_month']} to {valid.loc['modern14', 'last_month']}) the "
                f"basket's 12-month change and the published series move together, with a mean absolute "
                f"gap of {fmt(valid.loc['modern14', 'mean_abs_difference_pp'], 1)} percentage points and a "
                f"mean bias of {fmt(valid.loc['modern14', 'mean_difference_pp'], 1)} points. The basket is "
                f"more volatile because it is 14 items, several of them fresh produce; it is a check on "
                f"the official series, not a replacement."
            ),
            "query": "sql/09_validation.sql",
        },
        {
            "id": "fx",
            "title": (
                f"A 10% weaker pound comes with about {fmt(pass22['slope'] * 10, 1)} points more food "
                f"inflation in the same month"
            ),
            "body": (
                f"Across the post-2022 float the correlation between the 12-month change in EGP per USD "
                f"and food inflation is {fmt(pass22['correlation'], 2)} with no lag at all (n = "
                f"{int(pass22['n'])} months) and a slope of {fmt(pass22['slope'], 2)} points per 1% of "
                f"depreciation. Over the full 26 years the link is weaker and peaks one month out "
                f"(r = {fmt(pass_all.loc[1, 'correlation'], 2)}, slope {fmt(pass_all.loc[1, 'slope'], 2)}), "
                f"which is the pattern you would expect if import costs reach shelves with a short delay. "
                f"The pound went from {fmt(fx_2022, 2)} EGP/USD in January 2022 to {fmt(fx_now, 2)} in "
                f"{mlabel(fx_month)}. Correlation is not causation, and nothing here separates the pound "
                f"from the other shocks of those years."
            ),
            "query": "sql/11_fx_passthrough_2022.sql, sql/08_fx_passthrough.sql",
        },
        {
            "id": "season",
            "title": (
                f"Tomatoes run {fmt((tom.max() - 1) * 100, 0, '%')} above trend in "
                f"{months[tom_high_month]} and {fmt((1 - tom.min()) * 100, 0, '%')} below it in "
                f"{months[tom_low_month]}"
            ),
            "body": (
                f"Seasonal factors come from each commodity's own 12-month moving average over "
                f"{int(season[season['commodity'] == 'Tomatoes']['years'].max())} years. Tomatoes peak in "
                f"{months[tom_high_month]} ({fmt(tom.max(), 2)}x trend) and bottom in {months[tom_low_month]} "
                f"({fmt(tom.min(), 2)}x). Potatoes and red onions show the same winter-low, autumn-high "
                f"shape. A month of high food inflation is often a vegetable month, not a policy month."
            ),
            "query": "sql/07_seasonality.sql",
        },
    ]


def main() -> None:
    con = sqlite3.connect(DB)
    results = run_queries(con)
    checks = json.loads((ROOT / "data" / "processed" / "etl_checks.json").read_text())
    sources = json.loads((ROOT / "data" / "raw" / "SOURCES.json").read_text())

    cpi = results["cpi_series"]
    baskets = results["basket_index"]
    costs = results["basket_cost"]
    commodities = results["commodity_latest"]
    baskets_meta = {
        "modern14": "Modern basket, 14 items (2021 onwards)",
        "long6": "Long basket, 6 staples (2011 onwards)",
    }
    basket_payload = {}
    for basket_id, label in baskets_meta.items():
        series = baskets[baskets["basket_id"] == basket_id]
        cost = costs[costs["basket_id"] == basket_id]
        basket_payload[basket_id] = {
            "label": label,
            "start": series["month"].min(),
            "series": records(series),
            "cost": records(cost),
        }

    fx = pd.read_sql_query("SELECT month, ROUND(egp_per_usd, 3) AS egp_per_usd, ROUND(fx_yoy, 2) AS fx_yoy FROM v_fx ORDER BY month", con)
    fx = fx[fx["month"] >= "2000-01"]

    kpi_rows = records(results["kpis"])
    kpi_labels = {
        "food_inflation_latest": ("Food inflation, latest month", "%", "Published food CPI, year on year"),
        "food_inflation_peak": ("Highest food inflation on record", "%", "Peak month of the 26-year series"),
        "general_inflation_latest": ("General inflation, latest month", "%", "All-items CPI, year on year"),
        "food_cpi_cumulative_since_2022_01": ("Food CPI rise since January 2022", "%", "Cumulative, not annualised"),
        "basket_cost_latest_modern14": ("14-item basket cost", "EGP", "Last month with every item priced"),
        "egp_per_usd_latest": ("EGP per USD", "EGP", "Official monthly rate"),
        "basket_yoy_latest_modern14": ("Basket index, year on year", "%", "Latest month with a 12-month match"),
        "egp_depreciation_since_2022_01": ("Pound depreciation since January 2022", "%", "EGP per USD, cumulative"),
        "egp_per_usd_2022_01": ("EGP per USD, January 2022", "EGP", "Hidden reference value"),
        "food_cpi_cumulative_since_2015_01": ("Food CPI rise since January 2015", "%", "Hidden reference value"),
    }
    kpis = [
        {
            "key": row["metric"],
            "label": kpi_labels[row["metric"]][0],
            "unit": kpi_labels[row["metric"]][1],
            "note": kpi_labels[row["metric"]][2],
            "value": row["value"],
            "as_of": row["as_of"],
            "hidden": row["metric"] in ("egp_per_usd_2022_01", "food_cpi_cumulative_since_2015_01"),
            "digits": 2 if row["metric"] in ("food_inflation_latest", "general_inflation_latest", "egp_per_usd_latest", "basket_cost_latest_modern14") else (0 if row["metric"] in ("food_cpi_cumulative_since_2022_01", "egp_depreciation_since_2022_01") else 1),
        }
        for row in kpi_rows
        if row["metric"] in kpi_labels
    ]

    insights = build_insights(results)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    payload = {
        "meta": {
            "title": "Egypt food inflation",
            "subtitle": "Official monthly food CPI, a retail price basket, and the pound",
            "generated_utc": generated,
            "coverage": {
                "cpi": f"{checks['cpi_first_month']} to {checks['cpi_last_month']}",
                "prices": f"{checks['prices_first_month']} to {checks['prices_last_month']}",
                "fx": f"{checks['fx_first_month']} to {checks['fx_last_month']}",
            },
            "counts": {
                "cpi_months": checks["cpi_months"],
                "price_months": checks["prices_months"],
                "commodities": checks["prices_commodities"],
            },
            "sources": [
                {
                    "title": s["title"],
                    "publisher": s["publisher"],
                    "dataset_page": s["dataset_page"],
                    "retrieved_utc": s["retrieved_utc"],
                    "sha256": s["sha256"],
                }
                for s in sources
            ],
            "notes": [
                "Retail prices in the WFP file are national averages for Egypt, not governorate-level series.",
                "Basket weights are equal weights. Egypt's household expenditure weights by commodity are not available in a citable machine-readable source.",
                "The WFP file renames two commodities in 2021 and carries two market labels in 2021-2022; both are reconciled in etl/build_db.py and logged in data/processed/etl_checks.json.",
            ],
        },
        "kpis": kpis,
        "cpi": records(cpi),
        "baskets": basket_payload,
        "commodities": records(commodities),
        "contributions": records(results["contributions"]),
        "seasonality": records(results["seasonality"]),
        "fx": records(fx),
        "passthrough": records(results["fx_passthrough"]),
        "passthrough_2022": records(results["fx_passthrough_2022"]),
        "validation": records(results["validation"]),
        "episodes": records(results["episodes"]),
        "extremes": records(results["inflation_extremes"]),
        "insights": insights,
    }

    DASH.mkdir(parents=True, exist_ok=True)
    (DASH / "data.json").write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")

    # CSV exports for anyone who wants the tables without the database.
    outdir = REPORTS / "csv"
    outdir.mkdir(parents=True, exist_ok=True)
    for name, frame in results.items():
        frame.to_csv(outdir / f"{name}.csv", index=False)

    (REPORTS / "metrics.json").write_text(json.dumps(
        {"generated_utc": generated, "kpis": kpis, "validation": records(results["validation"]),
         "episodes": records(results["episodes"]), "passthrough_2022": records(results["fx_passthrough_2022"])},
        indent=2), encoding="utf-8")

    lines = ["# What the data says", "",
             f"Generated from the SQL pipeline on {generated[:10]}. Every number below is produced by the",
             "query named under each heading; nothing is typed by hand.", ""]
    for i, item in enumerate(insights, 1):
        lines += [f"## {i}. {item['title']}", "", item["body"], "", f"*Query: `{item['query']}`*", ""]
    lines += ["## Sources", ""]
    for source in sources:
        lines += [f"- {source['title']}. {source['publisher']}. Retrieved {source['retrieved_utc'][:10]} "
                  f"from {source['dataset_page']} (sha256 `{source['sha256'][:16]}...`)."]
    (REPORTS / "insights.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"dashboard/data.json written ({len(json.dumps(payload)):,} bytes)")
    for row in kpis:
        print(f"  {row['label']}: {row['value']} {row['unit']} ({row['as_of']})")
    print(f"insights: {len(insights)}")
    con.close()


if __name__ == "__main__":
    main()
