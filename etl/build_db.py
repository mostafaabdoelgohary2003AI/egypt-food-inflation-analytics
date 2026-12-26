"""Clean the raw source files and load them into a SQLite analytics database.

Design notes (see docs/METHOD.md for the full write-up):
* The WFP file renames two commodities in 2021 ("Wheat flour" -> "Wheat flour
  (unpacked, 72%)", "Eggs" -> "Eggs (medium size)"). The 2021-2022 overlap shows
  identical prices for both names, so they are merged into one series.
* The same file carries two market labels ("National Average" until 2022-10 and
  "Cairo (national average)" from 2021-01). In the overlap the prices are equal,
  so duplicate (month, commodity) rows are collapsed to one value and the spread
  is recorded as a data-quality check.
* Basket weights are equal weights. Egypt's household expenditure survey weights
  by commodity are not part of any machine-readable open dataset we could cite,
  so the basket index is a cross-check on the official CPI, not a CPI clone.

Run: python etl/build_db.py
"""
from __future__ import annotations

import json
import pathlib
import sqlite3

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DB = PROCESSED / "food_inflation.db"

# Commodity names that are the same product under a different label.
CANONICAL = {
    "Wheat flour (unpacked, 72%)": "Wheat flour",
    "Eggs (medium size)": "Eggs",
}

DISPLAY = {
    "Beans (fava, dry)": "Fava beans (dry)",
    "Cheese (local, processed, Nesto)": "Processed cheese (Nesto, 8 pcs)",
    "Cucumbers (medium sized)": "Cucumbers",
    "Fish (tilapia)": "Tilapia",
    "Meat (chicken, farm)": "Chicken (farm, whole)",
    "Milk (fresh)": "Fresh milk",
    "Oil (cotton)": "Cottonseed oil (800 g)",
    "Wheat flour": "Wheat flour (unpacked, 72%)",
}

# Two baskets, both equal-weighted.
BASKETS = {
    "long6": {
        "label": "Long basket, 6 staples (2011 onwards)",
        "items": ["Beans (fava, dry)", "Lentils", "Pasta", "Rice", "Sugar", "Tomatoes"],
        "start": "2011-01",
    },
    "modern14": {
        "label": "Modern basket, 14 items (2021 onwards)",
        "items": [
            "Beans (fava, dry)", "Cheese (local, processed, Nesto)", "Cucumbers (medium sized)",
            "Eggs", "Fish (tilapia)", "Lentils", "Meat (chicken, farm)", "Milk (fresh)",
            "Oil (cotton)", "Pasta", "Rice", "Sugar", "Tomatoes", "Wheat flour",
        ],
        "start": "2021-01",
    },
}

CPI_ITEMS = {
    "Consumer Prices, Food Indices (2015 = 100)": "food_index",
    "Consumer Prices, General Indices (2015 = 100)": "general_index",
    "Food price inflation": "food_inflation_yoy",
}


def build_prices(checks: dict) -> pd.DataFrame:
    prices = pd.read_csv(RAW / "wfp_food_prices_egy.csv", parse_dates=["date"])
    prices["commodity"] = prices["commodity"].replace(CANONICAL)
    # "Unit" and "1 piece" are the same thing for eggs; unify the unit label.
    prices["unit"] = prices["unit"].replace({"Unit": "piece", "1 piece": "piece"})
    prices["month"] = prices["date"].dt.strftime("%Y-%m")

    unit_conflicts = (
        prices.groupby("commodity")["unit"].nunique().loc[lambda s: s > 1]
    )
    if len(unit_conflicts):
        raise SystemExit(f"unit conflict inside a commodity: {unit_conflicts.to_dict()}")

    # Two market labels overlap in 2021-2022. The "National Average" series stops
    # updating and repeats old values there, while "Cairo (national average)"
    # carries the live series, so the overlap keeps the Cairo row and drops the
    # other one instead of averaging two different things.
    prices["market_priority"] = (prices["market"] == "Cairo (national average)").map({True: 0, False: 1})
    spread = (
        prices.groupby(["month", "commodity"])["price"]
        .agg(["size", "min", "max"])
        .assign(diff=lambda d: d["max"] - d["min"])
    )
    differing = spread[(spread["size"] > 1) & (spread["diff"] > 0.01)]
    checks["overlapping_month_commodity_pairs"] = int((spread["size"] > 1).sum())
    checks["overlap_pairs_with_different_prices"] = int(len(differing))
    checks["overlap_max_price_difference_egp"] = (
        float(differing["diff"].max()) if len(differing) else 0.0
    )
    checks["overlap_pairs_dropped"] = {k: int(v) for k, v in differing.groupby(level=1).size().items()}

    prices = prices.sort_values(["month", "commodity", "market_priority"])
    grouped = prices.groupby(["month", "commodity"], as_index=False).agg(
        price_egp=("price", "first"),
        rows=("price", "size"),
        unit=("unit", "first"),
        category=("category", "first"),
    )
    checks["prices_months"] = int(grouped["month"].nunique())
    checks["prices_commodities"] = int(grouped["commodity"].nunique())
    checks["prices_first_month"] = grouped["month"].min()
    checks["prices_last_month"] = grouped["month"].max()
    checks["merged_commodity_names"] = CANONICAL

    return grouped[["month", "commodity", "unit", "category", "price_egp", "rows"]]


def build_cpi(checks: dict) -> pd.DataFrame:
    cpi = pd.read_csv(RAW / "faostat_cpi_egy.csv", parse_dates=["StartDate"])
    cpi = cpi[cpi["Item"].isin(CPI_ITEMS)].copy()
    cpi["item"] = cpi["Item"].map(CPI_ITEMS)
    cpi["month"] = cpi["StartDate"].dt.strftime("%Y-%m")

    wide = cpi.pivot_table(index="month", columns="item", values="Value", aggfunc="last")
    flags = cpi.pivot_table(index="month", columns="item", values="Flag", aggfunc="last")
    wide.columns.name = None
    flags.columns = [f"{c}_flag" for c in flags.columns]
    out = wide.join(flags).reset_index()

    for column in ("food_index", "general_index", "food_inflation_yoy"):
        if column not in out:
            raise SystemExit(f"missing CPI column {column}")
    checks["cpi_months"] = int(out["month"].nunique())
    checks["cpi_first_month"] = out["month"].min()
    checks["cpi_last_month"] = out["month"].max()
    checks["cpi_missing_months"] = int(
        len(pd.period_range(out["month"].min(), out["month"].max(), freq="M"))
        - out["month"].nunique()
    )
    checks["cpi_flag_counts"] = cpi["Flag"].value_counts().to_dict()
    return out


def build_fx(checks: dict) -> pd.DataFrame:
    fx = pd.read_csv(RAW / "faostat_fx_egy.csv")
    monthly = fx[fx["Months Code"].between(7001, 7012)].copy()
    monthly["month_num"] = monthly["Months Code"] - 7000
    monthly["month"] = (
        monthly["Year"].astype(int).astype(str)
        + "-"
        + monthly["month_num"].astype(int).map(lambda m: f"{m:02d}")
    )
    monthly = monthly[["month", "Value"]].rename(columns={"Value": "egp_per_usd"})
    monthly = monthly.groupby("month", as_index=False)["egp_per_usd"].last()
    checks["fx_months"] = int(monthly["month"].nunique())
    checks["fx_first_month"] = monthly["month"].min()
    checks["fx_last_month"] = monthly["month"].max()
    return monthly


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    checks: dict = {}

    prices = build_prices(checks)
    cpi = build_cpi(checks)
    fx = build_fx(checks)

    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    prices.to_sql("prices", con, index=False)
    cpi.to_sql("cpi", con, index=False)
    fx.to_sql("fx", con, index=False)

    basket_rows = []
    for basket_id, spec in BASKETS.items():
        weight = 1.0 / len(spec["items"])
        for item in spec["items"]:
            basket_rows.append((basket_id, spec["label"], spec["start"], item, weight))
    pd.DataFrame(
        basket_rows, columns=["basket_id", "label", "start_month", "commodity", "weight"]
    ).to_sql("baskets", con, index=False)

    display_rows = [
        (item, DISPLAY.get(item, item), unit, category)
        for item, unit, category in prices[["commodity", "unit", "category"]]
        .drop_duplicates()
        .sort_values("commodity")
        .itertuples(index=False)
    ]
    pd.DataFrame(
        display_rows, columns=["commodity", "display_name", "unit", "category"]
    ).to_sql("commodity_meta", con, index=False)

    sources = json.loads((RAW / "SOURCES.json").read_text(encoding="utf-8"))
    pd.DataFrame(sources).to_sql("sources", con, index=False)

    con.execute("CREATE UNIQUE INDEX idx_prices ON prices(month, commodity)")
    con.execute("CREATE UNIQUE INDEX idx_cpi ON cpi(month)")
    con.execute("CREATE UNIQUE INDEX idx_fx ON fx(month)")
    con.commit()

    schema = (ROOT / "sql" / "00_schema.sql").read_text(encoding="utf-8")
    con.executescript(schema)
    con.commit()
    con.close()

    # Basket coverage per month, used by the analysis layer to know which months
    # have a complete basket.
    for basket_id, spec in BASKETS.items():
        subset = prices[prices["commodity"].isin(spec["items"])]
        counts = subset.groupby("month")["commodity"].nunique()
        checks[f"basket_{basket_id}_full_months"] = int((counts == len(spec["items"])).sum())
        full = counts[counts == len(spec["items"])]
        if len(full):
            checks[f"basket_{basket_id}_last_full_month"] = full.index.max()

    checks["db_path"] = str(DB.relative_to(ROOT))
    (PROCESSED / "etl_checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
