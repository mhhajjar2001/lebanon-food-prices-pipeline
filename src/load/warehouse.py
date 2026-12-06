"""Create and verify a complete warehouse before replacing the previous copy."""
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from src.quality.checks import require

SCHEMA = Path(__file__).with_name("schema.sql")


def load(path, wfp, food, macro, quarantine, annual, staples, joined, indicators):
    tables = {
        "dim_month": food[["month", "year"]].drop_duplicates(),
        "dim_market": food[["market_id", "market", "governorate", "district"]].drop_duplicates(),
        "dim_product": food[["commodity_id", "unit", "commodity", "category"]].drop_duplicates(),
        "fact_price": food[["month", "market_id", "commodity_id", "unit", "price"]].rename(
            columns={"price": "price_lbp"}),
        "national_annual": indicators,
        "annual_series": annual,
        "annual_staple": staples,
        "annual_governorate": joined[["governorate", "year", "price_index", "since_2019_pct",
                                      "annual_change_pct"]],
        "stg_wfp": wfp,
        "stg_world_bank": macro,
        "quarantine": quarantine,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temporary:
        replacement = Path(temporary) / "warehouse.sqlite"
        with closing(sqlite3.connect(replacement)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript(SCHEMA.read_text(encoding="utf-8"))
            for name, frame in tables.items():
                frame.to_sql(name, db, if_exists="append", index=False)
            require("Fact load equals scoped WFP records",
                    db.execute("SELECT COUNT(*) FROM fact_price").fetchone()[0] == len(food))
            require("All warehouse foreign keys resolve",
                    not db.execute("PRAGMA foreign_key_check").fetchall())
            require("SQLite integrity", db.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
            require("SQL annual join preserves regional rows",
                    db.execute("SELECT COUNT(*) FROM annual_comparison").fetchone()[0] == len(joined))
        replacement.replace(path)
    return {name: len(frame) for name, frame in tables.items()}
