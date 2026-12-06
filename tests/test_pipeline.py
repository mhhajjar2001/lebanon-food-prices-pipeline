"""Synthetic data is generated inside pytest's temporary directory only."""
import base64
import json
import shutil
import sqlite3
from contextlib import closing

import numpy as np
import pandas as pd
import pytest
from requests.exceptions import RetryError
from urllib3.response import HTTPResponse

from dashboard.app import create_app
import run_pipeline
from run_pipeline import run
from src.extract.sources import CATALOGUE, INDICATORS, SourceRetry, digest, extract, read_snapshot
from src.transform.analysis import GOVERNORATES, STAPLES, price_index
from src.transform.staging import clean_food, clean_macro


def food_row(governorate="Akkar", market=1, commodity="Eggs", product=1,
             year=2019, month=1, price="100"):
    return dict(date=f"{year}-{month:02}-15", admin1=governorate, admin2=governorate,
                market=governorate, market_id=str(market), commodity=commodity,
                commodity_id=str(product), unit=STAPLES[commodity], category="food",
                priceflag="actual", pricetype="Retail", currency="LBP", price=price,
                usdprice="1", latitude="34", longitude="36")


def test_price_index():
    result = price_index(pd.Series([10, 30]), pd.Series([10, 20]))
    assert list(result) == [100, 150]


def test_zero_baseline():
    with pytest.raises(ValueError, match="positive"):
        price_index(pd.Series([10]), pd.Series([0]))


def test_rate_limit_respects_retry_after(monkeypatch):
    waits = []
    monkeypatch.setattr("src.extract.sources.time.sleep", waits.append)
    retry = SourceRetry()
    retry.sleep(HTTPResponse(status=429, headers={"Retry-After": "12"}))
    assert waits == [12]
    with pytest.raises(RetryError, match="cooldown"):
        retry.sleep(HTTPResponse(status=503, headers={"Retry-After": "90"}))
    assert waits == [12]


@pytest.mark.parametrize("changed_metadata", [False, True])
def test_world_bank_rejects_inconsistent_pagination(tmp_path, monkeypatch, changed_metadata):
    class Response:
        def __init__(self, content):
            self.content = content

        def raise_for_status(self):
            pass

    def fetch(_session, url, timeout):
        download = "https://example.invalid/prices.csv"
        if url == CATALOGUE:
            catalogue = {"result": {"resources": [
                {"name": "Lebanon - Food Prices", "format": "CSV", "url": download}
            ]}}
            return Response(json.dumps(catalogue).encode())
        if url == download:
            return Response(b"date,market_id,commodity_id,price\n" + b"2019-01-01,1,1,2\n" * 50)
        page = int(url.rsplit("=", 1)[1])
        metadata = dict(page=page, pages=2, total=2 + int(changed_metadata and page == 2))
        rows = [dict(countryiso3code="LBN", date="2022")]
        return Response(json.dumps([metadata, rows]).encode())

    monkeypatch.setattr("src.extract.sources.requests.Session.get", fetch)
    expected = "pagination changed" if changed_metadata else "Overlapping World Bank pages"
    with pytest.raises(ValueError, match=expected):
        extract(tmp_path)
    assert not list(tmp_path.glob("*/manifest.json"))


def test_quarantine_and_duplicates():
    good = food_row()
    invalid = food_row(month=2, price="-1")
    conflict_a = food_row(month=3, price="20")
    conflict_b = food_row(month=3, price="30")
    _, scoped, quarantine, counts = clean_food(pd.DataFrame(
        [good, good, invalid, conflict_a, conflict_b, food_row(year=2018)]))
    assert len(scoped) == 1
    assert [row["reason"] for row in quarantine] == [
        "invalid price", "conflicting monthly key", "conflicting monthly key"]
    assert counts == dict(loaded=1, excluded=1, deduplicated=1, quarantined=3)


def test_quarantine_missing_category_and_invalid_sqlite_key():
    rows = [dict(food_row(), category=""),
            dict(food_row(month=2), market_id="9223372036854775808"),
            dict(food_row(month=3), market_id="9223372036854775807")]
    _, scoped, quarantine, counts = clean_food(pd.DataFrame(rows))
    assert scoped["market_id"].tolist() == ["9223372036854775807"]
    assert [row["reason"] for row in quarantine] == [
        "missing commodity category", "invalid market_id"]
    assert counts == dict(loaded=1, excluded=0, deduplicated=0, quarantined=2)


def test_world_bank_unpublished_and_invalid_values():
    records = [(2019, INDICATORS[0], None), (2019, INDICATORS[1], 1507.5),
               (2020, INDICATORS[1], -1), (2020, INDICATORS[0], "invalid")]
    raw = pd.DataFrame([
        dict(country="LBN", year=year, indicator=indicator, value=value,
             file="wb.json", row_number=index)
        for index, (year, indicator, value) in enumerate(records, start=1)
    ])
    staged, quarantine, counts = clean_macro(raw)
    assert staged["value"].isna().tolist() == [True, False]
    assert [row["reason"] for row in quarantine] == [
        "nonpositive exchange rate", "invalid indicator value"]
    assert counts == dict(staged=2, deduplicated=0, quarantined=2, unpublished=1)


@pytest.fixture
def snapshot(tmp_path):
    folder = tmp_path / "synthetic-raw"
    folder.mkdir()
    rows = [
        food_row(gov, market, commodity, product, year, month,
                 str(100 * (1 + market * (year - 2019))))
        for market, gov in enumerate(sorted(GOVERNORATES), 1)
        for product, commodity in enumerate(STAPLES, 1)
        for year in range(2019, 2023)
        for month in range(1, 13)
    ]
    pd.DataFrame(rows).to_csv(folder / "wfp.csv", index=False)
    entries = [dict(source="WFP/HDX", file="wfp.csv", records=len(rows))]
    for indicator in INDICATORS:
        values = [dict(countryiso3code="LBN", date=str(year), indicator={"id": indicator},
                       value=100 if year != 2021 or indicator == INDICATORS[1] else None)
                  for year in [2019, 2020, 2021, 2023, 2024, 2025]]
        file = f"wb_{indicator}_1.json"
        metadata = dict(page=1, pages=1, total=len(values))
        (folder / file).write_text(json.dumps([metadata, values]), encoding="utf-8")
        entries.append(dict(source="World Bank", file=file, records=len(values)))
    for entry in entries:
        entry["sha256"] = digest((folder / entry["file"]).read_bytes())
    (folder / "manifest.json").write_text(json.dumps(entries), encoding="utf-8")
    return folder


def dump(path):
    with closing(sqlite3.connect(path)) as db:
        return list(db.iterdump())


@pytest.mark.parametrize("edit", ["missing_entry", "duplicate_entry"])
def test_replay_rejects_incomplete_or_repeated_manifest_entries(snapshot, edit):
    path = snapshot / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if edit == "missing_entry":
        manifest.pop()
    else:
        manifest.append(manifest[-1])
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="file inventory"):
        read_snapshot(snapshot)


def test_replay_rejects_missing_world_bank_page_even_if_manifest_agrees(snapshot):
    path = snapshot / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    entry = manifest[-1]
    first = snapshot / entry["file"]
    metadata, values = json.loads(first.read_bytes())
    metadata["pages"] = 2
    metadata["total"] += 1
    content = json.dumps([metadata, values]).encode("utf-8")
    first.write_bytes(content)
    entry["sha256"] = digest(content)
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="World Bank pages are incomplete"):
        read_snapshot(snapshot)


def test_does_not_publish_if_manifest_changes(tmp_path, snapshot, monkeypatch):
    original_stage = run_pipeline.stage

    def stage_and_change(raw, manifest, staging):
        tables = original_stage(raw, manifest, staging)
        path = raw / "manifest.json"
        updated = json.loads(path.read_text(encoding="utf-8"))
        updated[0]["extracted_at"] = "2026-12-06T00:00:00Z"
        path.write_text(json.dumps(updated), encoding="utf-8")
        return tables

    monkeypatch.setattr(run_pipeline, "stage", stage_and_change)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="manifest changed"):
        run(output, snapshot)
    assert not (output / "warehouse.sqlite").exists()


def test_does_not_publish_if_raw_snapshot_changes(tmp_path, snapshot, monkeypatch):
    original_stage = run_pipeline.stage

    def stage_and_change(raw, manifest, staging):
        tables = original_stage(raw, manifest, staging)
        with (raw / "wfp.csv").open("ab") as file:
            file.write(b"\n")
        return tables

    monkeypatch.setattr(run_pipeline, "stage", stage_and_change)
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="Raw file hash changed"):
        run(output, snapshot)
    assert not (output / "warehouse.sqlite").exists()


def dashboard_figures(app, client, governorate):
    output, = app.callback_map
    response = client.post("/_dash-update-component", json={
        "output": output,
        "outputs": [{"id": graph, "property": "figure"} for graph in ("ranking", "trend", "context")],
        "inputs": [{"id": "governorate", "property": "value", "value": governorate}],
        "state": [], "changedPropIds": ["governorate.value"],
    })
    assert response.status_code == 200
    return response.json["response"]


def test_dashboard_refreshes_all_charts_after_data_change(tmp_path, snapshot):
    data = tmp_path / "output"
    run(data, snapshot)
    db_path = data / "warehouse.sqlite"
    app = create_app(db_path)
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute("UPDATE annual_governorate SET since_2019_pct=123, price_index=223 "
                   "WHERE governorate='Akkar' AND year=2022")
        db.execute("UPDATE national_annual SET inflation_pct=321 WHERE year=2025")
    charts = dashboard_figures(app, app.server.test_client(), "Akkar")

    def values(chart, axis):
        encoded = chart[axis]
        if isinstance(encoded, dict):
            return np.frombuffer(base64.b64decode(encoded["bdata"]), dtype=encoded["dtype"])
        return encoded

    ranking = charts["ranking"]["figure"]["data"][0]
    assert values(ranking, "x")[values(ranking, "y").index("Akkar")] == 123
    assert values(charts["trend"]["figure"]["data"][0], "y")[-1] == 223
    assert values(charts["context"]["figure"]["data"][1], "y")[-1] == 321


def test_end_to_end_replay_dashboard_and_history(tmp_path, snapshot):
    data = tmp_path / "output"
    history = tmp_path / "history.sqlite"
    raw = {file.name: file.read_bytes() for file in snapshot.iterdir()}
    report = run(data, snapshot, history)
    db_path = data / "warehouse.sqlite"
    first = dump(db_path)
    assert report["tables"]["fact_price"] == 768
    assert run(data, snapshot, history) == report
    assert first == dump(db_path)
    assert raw == {file.name: file.read_bytes() for file in snapshot.iterdir()}
    with closing(sqlite3.connect(db_path)) as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT COUNT(*) FROM annual_comparison").fetchone() == (32,)
        assert db.execute("SELECT COUNT(*) FROM annual_comparison WHERE year=2022 "
                          "AND inflation_pct IS NULL").fetchone() == (8,)
        assert db.execute("SELECT since_2019_pct FROM annual_governorate "
                          "WHERE governorate='Akkar' AND year=2022").fetchone() == (300.0,)
    app = create_app(db_path)
    client = app.server.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/_dash-layout").status_code == 200
    for governorate in ("Akkar", "Beirut"):
        charts = dashboard_figures(app, client, governorate)
        assert governorate in charts["trend"]["figure"]["layout"]["title"]["text"]
        assert charts["context"]["figure"]["data"][0]["name"] == f"{governorate} staple basket"
    # Restore a copy as a new runner would, then retain history when replay fails.
    restored = tmp_path / "restored.sqlite"
    shutil.copyfile(history, restored)
    with pytest.raises(FileNotFoundError):
        run(data, tmp_path / "missing", restored)
    with closing(sqlite3.connect(restored)) as db:
        assert db.execute("SELECT status, rows_processed FROM pipeline_runs ORDER BY run_id"
                          ).fetchall() == [("success", 780), ("success", 780), ("failed", 0)]
    assert first == dump(db_path)
