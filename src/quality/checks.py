"""Validate row dispositions and warehouse invariants."""
import logging

import numpy as np


def require(name, condition):
    if not condition:
        raise ValueError(f"Data quality failed: {name}")
    logging.info("Data quality passed: %s", name)


def check_food(food, key, total, counts):
    require("WFP row counts reconcile", sum(counts.values()) == total)
    require("Unique monthly WFP keys", not food.duplicated(key).any())
    require("Required WFP fields", food[key + ["price", "governorate"]].notna().all().all())
    require("Finite positive WFP prices", (np.isfinite(food["price"]) & food["price"].gt(0)).all())
    require("Valid WFP month format", food["month"].str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").all())
    require("Accepted retail WFP categories",
            (food["currency"].eq("LBP") & food["price_type"].eq("Retail")
             & food["price_flag"].eq("actual")).all())
