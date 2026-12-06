"""Compute a fixed-cohort annual index and match it to annual national indicators."""
import logging

import pandas as pd

STAPLES = {"Lentils (red)": "KG", "Eggs": "30 pcs"}
GOVERNORATES = {"Akkar", "Baalbek-El Hermel", "Beirut", "Bekaa", "El Nabatieh",
                "Mount Lebanon", "North", "South"}
BASE, END = 2019, 2022


def price_index(annual_price, baseline):
    if (baseline <= 0).any():
        raise ValueError("Baselines must be positive")
    return annual_price.div(baseline).mul(100)


def compare(food, macro):
    selection = food[
        food["year"].between(BASE, END)
        & food["commodity"].map(STAPLES).eq(food["unit"])
        & food["currency"].eq("LBP")
        & food["price_type"].eq("Retail")
        & food["price_flag"].eq("actual")
    ]
    series = ["governorate", "market_id", "commodity_id", "commodity", "unit"]
    annual = selection.groupby(series + ["year"], as_index=False).agg(
        annual_price=("price", "mean"), months=("month", "nunique"))
    annual = annual[annual["months"].eq(12)].copy()
    complete = annual.groupby(series)["year"].transform("size").eq(END - BASE + 1)
    annual = annual[complete].sort_values(series + ["year"]).copy()
    annual["price_index"] = price_index(
        annual["annual_price"], annual.groupby(series)["annual_price"].transform("first"))
    staples = annual.groupby(["governorate", "commodity", "year"], as_index=False).agg(
        price_index=("price_index", "mean"), markets=("market_id", "nunique"))
    if any(set(staples.loc[staples["commodity"].eq(food), "governorate"]) != GOVERNORATES
           for food in STAPLES):
        raise ValueError("Fixed comparison lacks a complete staple cohort in a governorate")
    regional = staples.groupby(["governorate", "year"], as_index=False).agg(
        price_index=("price_index", "mean"))
    regional["since_2019_pct"] = regional["price_index"] - 100
    regional["annual_change_pct"] = regional.groupby("governorate")["price_index"].pct_change() * 100
    regional["country"] = "LBN"
    indicators = macro.pivot(index=["country", "year"], columns="indicator",
                             values="value").reset_index()
    indicators = indicators.rename(columns={"FP.CPI.TOTL.ZG": "inflation_pct",
                                            "PA.NUS.FCRF": "official_lbp_per_usd"})
    joined = regional.merge(indicators, on=["country", "year"], how="left",
                            validate="many_to_one", indicator=True)
    unmatched = joined.loc[joined["_merge"].eq("left_only"), "year"].unique().tolist()
    missing = {column: sorted(joined.loc[joined[column].isna(), "year"].unique().tolist())
               for column in ["inflation_pct", "official_lbp_per_usd"]}
    logging.info("Annual join: regional=%d national=%d joined=%d unmatched years=%s missing=%s",
                 len(regional), len(indicators), len(joined), unmatched, missing)
    if len(joined) != len(regional):
        raise ValueError("Annual join changed the regional row count")
    logging.info("Cohort: candidate months=%d complete series-years=%d staple-years=%d",
                 len(selection), len(annual), len(staples))
    return annual, staples, joined.drop(columns="_merge"), indicators
