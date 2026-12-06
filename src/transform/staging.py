"""Profile raw data, then classify rows and standardize staging columns."""
import json
import logging

import numpy as np
import pandas as pd

from src.extract.sources import INDICATORS
from src.quality.checks import check_food, require
from src.transform.analysis import GOVERNORATES

KEY = ["month", "market_id", "commodity_id", "unit", "price_type", "currency", "price_flag"]
FOOD_NAMES = {"date": "observation_date", "admin1": "governorate", "admin2": "district",
              "priceflag": "price_flag", "pricetype": "price_type"}
QUARANTINE = ["source", "file", "row_number", "reason", "raw_record"]


def profile(frame, categories, numerics, date):
    ranges = {}
    for column in numerics:
        numeric = pd.to_numeric(frame[column], errors="coerce")
        finite = numeric[np.isfinite(numeric)]
        ranges[column] = dict(min=None if finite.empty else float(finite.min()),
                              max=None if finite.empty else float(finite.max()),
                              non_numeric=int((frame[column].notna() & numeric.isna()).sum()),
                              non_positive=int(numeric.le(0).sum()))
    values = frame[date].dropna().astype(str)
    formats = values.str.replace(r"\d", "0", regex=True).value_counts().to_dict()
    return dict(rows=len(frame), columns=list(frame), column_count=len(frame.columns),
                types=frame.dtypes.astype(str).to_dict(), missing=frame.isna().sum().to_dict(),
                exact_duplicates=int(frame.duplicated().sum()),
                unique_values=frame.nunique().to_dict(), ranges=ranges,
                date_min=None if values.empty else values.min(),
                date_max=None if values.empty else values.max(), date_formats=formats,
                categories={c: frame[c].value_counts().to_dict() for c in categories})


def quarantine_rows(raw, reasons, source, file, first_row):
    return [dict(source=source, file=file, row_number=int(index) + first_row,
                 reason=reason, raw_record=json.dumps(raw.loc[index].to_dict(), ensure_ascii=False))
            for index, reason in reasons.items() if reason]


def mark(reasons, invalid, message):
    for index in reasons.index[invalid]:
        reasons.loc[index] = " | ".join(filter(None, [reasons.loc[index], message]))


def clean_food(raw):
    food = raw.rename(columns=FOOD_NAMES).copy()
    for column in food:
        food[column] = (food[column].astype("string").str.replace(r"\s+", " ", regex=True)
                        .str.strip().replace(["", "#N/A", "N/A", "NULL"], pd.NA))
    dates = pd.to_datetime(food["observation_date"], format="%Y-%m-%d", errors="coerce")
    food["month"] = dates.dt.strftime("%Y-%m")
    food["year"] = dates.dt.year.astype("Int64")
    food["price"] = pd.to_numeric(food["price"], errors="coerce")
    food["currency"] = food["currency"].str.upper()
    food["price_type"] = food["price_type"].str.title()
    food["price_flag"] = food["price_flag"].str.lower()
    reasons = pd.Series("", index=raw.index, dtype="object")
    mark(reasons, dates.isna() | ~food["year"].between(1900, 2100).fillna(False), "invalid date")
    mark(reasons, food[["market", "commodity", "unit", "price_type", "price_flag",
                        "currency"]].isna().any(axis=1), "missing series field")
    mark(reasons, food["category"].isna(), "missing commodity category")
    for column in ["market_id", "commodity_id"]:
        ids = food[column]
        # Validate as text to avoid floating-point rounding near SQLite's integer limit.
        valid_id = (ids.str.fullmatch(r"[1-9][0-9]{0,18}")
                    & (ids.str.len().lt(19) | ids.le("9223372036854775807")))
        mark(reasons, ~valid_id.fillna(False), f"invalid {column}")
    mark(reasons, ~food["governorate"].isin(GOVERNORATES), "unknown governorate")
    mark(reasons, ~np.isfinite(food["price"]).fillna(False) | ~food["price"].gt(0).fillna(False),
         "invalid price")
    valid = food[reasons.eq("")].copy()
    duplicates = valid.duplicated()
    valid = valid[~duplicates].copy()
    conflicts = valid.duplicated(KEY, keep=False)
    mark(reasons, reasons.index.isin(valid.index[conflicts]), "conflicting monthly key")
    valid = valid[~conflicts].copy()
    # Stable source IDs must point to one market or one commodity description.
    for identifier, columns in [("market_id", ["market", "governorate", "district"]),
                                ("commodity_id", ["commodity", "category"])]:
        variants = valid[[identifier, *columns]].drop_duplicates()
        ambiguous = variants.loc[variants.duplicated(identifier, keep=False), identifier]
        mark(reasons, reasons.index.isin(valid.index[valid[identifier].isin(ambiguous)]),
             f"inconsistent {identifier} description")
    valid = food.loc[valid.index[reasons.loc[valid.index].eq("")]].copy()
    quarantine = quarantine_rows(raw, reasons, "WFP/HDX", "wfp.csv", 2)
    scoped = valid[valid["price_type"].eq("Retail") & valid["currency"].eq("LBP")
                   & valid["price_flag"].eq("actual") & valid["year"].ge(2019)
                   & ~valid["category"].str.lower().isin(["non-food", "miscellaneous"])
                   & ~valid["commodity"].str.startswith(("Fuel (", "Exchange rate ("))].copy()
    counts = dict(loaded=len(scoped), excluded=len(valid) - len(scoped),
                  deduplicated=int(duplicates.sum()), quarantined=len(quarantine))
    check_food(scoped, KEY, len(raw), counts)
    columns = ["observation_date", *KEY, "year", "governorate", "district", "market",
               "commodity", "category", "price"]
    return valid[columns], scoped[columns], quarantine, counts


def clean_macro(raw):
    macro = raw.drop(columns=["file", "row_number"]).copy()
    macro["year"] = pd.to_numeric(macro["year"], errors="coerce")
    macro["value"] = pd.to_numeric(macro["value"], errors="coerce")
    reasons = pd.Series("", index=raw.index, dtype="object")
    mark(reasons, ~macro["year"].between(1900, 2100) | macro["year"].mod(1).ne(0), "invalid year")
    mark(reasons, ~macro["country"].eq("LBN") | ~macro["indicator"].isin(INDICATORS),
         "unexpected country or indicator")
    mark(reasons, raw["value"].notna() & ~np.isfinite(macro["value"]), "invalid indicator value")
    mark(reasons, macro["indicator"].eq(INDICATORS[1]) & macro["value"].le(0),
         "nonpositive exchange rate")
    valid = macro[reasons.eq("")].copy()
    duplicates = valid.duplicated()
    valid = valid[~duplicates].copy()
    conflicts = valid.duplicated(["country", "year", "indicator"], keep=False)
    mark(reasons, reasons.index.isin(valid.index[conflicts]), "conflicting indicator key")
    valid = valid[~conflicts].copy()
    valid["year"] = valid["year"].astype(int)
    quarantine = [dict(source="World Bank", file=raw.at[i, "file"],
                       row_number=int(raw.at[i, "row_number"]), reason=reason,
                       raw_record=raw.loc[i].to_json()) for i, reason in reasons.items() if reason]
    counts = dict(staged=len(valid), deduplicated=int(duplicates.sum()),
                  quarantined=len(quarantine), unpublished=int(valid["value"].isna().sum()))
    require("World Bank row counts reconcile",
            counts["staged"] + counts["deduplicated"] + counts["quarantined"] == len(raw))
    require("Unique World Bank keys", not valid.duplicated(["country", "year", "indicator"]).any())
    require("Both World Bank indicators staged", set(valid["indicator"]) == set(INDICATORS))
    return valid, quarantine, counts


def stage(snapshot, manifest, staging):
    raw_food = pd.read_csv(snapshot / "wfp.csv", dtype="string", keep_default_na=False)
    records = []
    for entry in manifest:
        if entry["source"] != "World Bank":
            continue
        _, rows = json.loads((snapshot / entry["file"]).read_bytes())
        for row_number, row in enumerate(rows, start=1):
            records.append(dict(country=row["countryiso3code"], year=row["date"],
                                indicator=row["indicator"]["id"], value=row["value"],
                                file=entry["file"], row_number=row_number))
    raw_macro = pd.DataFrame(records)
    profiles = {
        "wfp": profile(raw_food.replace("", pd.NA),
                       ["admin1", "market", "commodity", "currency", "unit", "pricetype", "priceflag"],
                       ["price", "usdprice", "latitude", "longitude"], "date"),
        "world_bank": profile(raw_macro.drop(columns=["file", "row_number"]),
                              ["indicator", "country"], ["value"], "year"),
    }
    staging.mkdir(parents=True, exist_ok=True)
    (staging / "profiles.json").write_text(json.dumps(profiles, indent=2), encoding="utf-8")
    require("WFP manifest matches parsed records",
            len(raw_food) == sum(e["records"] for e in manifest if e["source"] == "WFP/HDX"))
    require("World Bank manifest matches parsed records",
            len(raw_macro) == sum(e["records"] for e in manifest if e["source"] == "World Bank"))
    wfp, food, wfp_bad, wfp_counts = clean_food(raw_food)
    macro, wb_bad, wb_counts = clean_macro(raw_macro)
    quarantine = pd.DataFrame(wfp_bad + wb_bad, columns=QUARANTINE)
    counts = {"wfp": {"extracted": len(raw_food), "staged": len(wfp), **wfp_counts},
              "world_bank": {"extracted": len(raw_macro), **wb_counts}}
    logging.info("Row dispositions: %s", counts)
    return wfp, food, macro, quarantine, counts
