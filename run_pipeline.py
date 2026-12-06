"""Run extraction, profiling, staging, validation and warehouse loading."""
import argparse
import json
import logging
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from src.extract.sources import extract, read_snapshot
from src.load.warehouse import load
from src.transform.analysis import compare
from src.transform.staging import stage

ROOT = Path(__file__).resolve().parent


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def run(data_dir, snapshot=None, run_log=None):
    started_at, started = utc_now(), monotonic()
    rows_processed, status = 0, "failed"
    logging.info("Pipeline started")
    try:
        snapshot = snapshot or extract(data_dir / "raw")
        manifest = read_snapshot(snapshot)
        rows_processed = sum(e["records"] for e in manifest
                             if e["source"] in {"WFP/HDX", "World Bank"})
        logging.info("Profiling and staging snapshot %s", snapshot.name)
        wfp, food, macro, quarantine, counts = stage(snapshot, manifest, data_dir / "staging")
        logging.info("Building fixed annual cohort and joining national indicators")
        analytical = compare(food, macro)
        # Verify the same manifest and payloads before publishing the warehouse.
        if read_snapshot(snapshot) != manifest:
            raise ValueError("Snapshot manifest changed during processing")
        logging.info("Loading SQLite warehouse")
        loaded = load(data_dir / "warehouse.sqlite", wfp, food, macro, quarantine, *analytical)
        report = dict(snapshot=snapshot.name, row_dispositions=counts, tables=loaded)
        (data_dir / "staging" / "counts.json").write_text(json.dumps(report, indent=2),
                                                        encoding="utf-8")
        status = "success"
        logging.info("Warehouse counts: %s", loaded)
        return report
    finally:
        ended_at = utc_now()
        try:
            if run_log is not None:
                run_log.parent.mkdir(parents=True, exist_ok=True)
                with closing(sqlite3.connect(run_log)) as db, db:
                    db.execute("""CREATE TABLE IF NOT EXISTS pipeline_runs (
                        run_id INTEGER PRIMARY KEY, started_at TEXT NOT NULL,
                        ended_at TEXT NOT NULL, rows_processed INTEGER NOT NULL,
                        status TEXT NOT NULL CHECK (status IN ('success', 'failed'))
                    )""")
                    db.execute("""INSERT INTO pipeline_runs
                        (started_at, ended_at, rows_processed, status) VALUES (?, ?, ?, ?)""",
                               (started_at, ended_at, rows_processed, status))
        finally:
            logging.info("Pipeline finished: %s, %d rows, %.2f seconds",
                         status, rows_processed, monotonic() - started)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--snapshot", type=Path, help="Replay a verified raw snapshot directory")
    parser.add_argument("--run-log", type=Path, help="Write operational history to this SQLite file")
    args = parser.parse_args()
    args.data_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(),
                                  logging.FileHandler(args.data_dir / "pipeline.log", encoding="utf-8")])
    try:
        run(args.data_dir, args.snapshot, args.run_log)
    except Exception:
        logging.exception("Pipeline failed")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
