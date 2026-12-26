"""Download the raw source files for the Egypt food inflation project.

All three files are published by HDX (data.humdata.org), which mirrors the
original producers: WFP VAM for retail food prices, FAOSTAT (built from CAPMAS
monthly CPI releases) for the consumer price index and the exchange rate.

Run: python etl/download_data.py
Writes the CSVs into data/raw/ and a provenance record in data/raw/SOURCES.json.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

SOURCES = [
    {
        "file": "wfp_food_prices_egy.csv",
        "title": "Egypt - Food Prices (WFP VAM retail prices, national average)",
        "publisher": "World Food Programme Vulnerability Analysis and Mapping (WFP VAM), via HDX",
        "dataset_page": "https://data.humdata.org/dataset/wfp-food-prices-for-egypt",
        "url": "https://data.humdata.org/dataset/230e991f-3438-4763-8044-e424b5a67bec/resource/561cea27-29af-40b8-bf3f-633c734cecb2/download/wfp_food_prices_egy.csv",
        "license": "CC BY-IGO",
    },
    {
        "file": "faostat_cpi_egy.csv",
        "title": "Egypt - Consumer price indices, monthly (food, general, food price inflation)",
        "publisher": "FAOSTAT consumer price indices, via HDX",
        "dataset_page": "https://data.humdata.org/dataset/egy-faostat-food-prices",
        "url": "https://data.humdata.org/dataset/cf5df9f6-ec62-43c0-942c-03b4b4b1e28b/resource/e029b312-c19b-479e-891e-26aa6ee2651c/download/egy_faostat_consumer_price_indices.csv",
        "license": "CC BY-4.0",
    },
    {
        "file": "faostat_fx_egy.csv",
        "title": "Egypt - Exchange rate, EGP per USD, monthly",
        "publisher": "FAOSTAT exchange rates, via HDX",
        "dataset_page": "https://data.humdata.org/dataset/egy-faostat-food-prices",
        "url": "https://data.humdata.org/dataset/cf5df9f6-ec62-43c0-942c-03b4b4b1e28b/resource/7b319dbf-a662-4a26-9f73-ee088ac646b4/download/egy_faostat_exchange_rates.csv",
        "license": "CC BY-4.0",
    },
]


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    retrieved = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    record = []
    for source in SOURCES:
        target = RAW / source["file"]
        request = urllib.request.Request(source["url"], headers={"User-Agent": "egypt-food-inflation/1.0"})
        with urllib.request.urlopen(request, timeout=120) as response:
            payload = response.read()
        target.write_bytes(payload)
        entry = dict(source)
        entry["retrieved_utc"] = retrieved
        entry["bytes"] = len(payload)
        entry["sha256"] = sha256(target)
        record.append(entry)
        print(f"{source['file']}: {len(payload):,} bytes, sha256 {entry['sha256'][:12]}...")

    (RAW / "SOURCES.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"provenance written to data/raw/SOURCES.json ({len(record)} sources, retrieved {retrieved})")


if __name__ == "__main__":
    main()
