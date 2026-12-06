"""Download public responses and retain the original bytes."""
import csv
import hashlib
import io
import json
import logging
import time
from datetime import datetime, timezone

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

CATALOGUE = "https://data.humdata.org/api/3/action/package_show?id=wfp-food-prices-for-lebanon"
WORLD_BANK = "https://api.worldbank.org/v2/country/LBN/indicator/"
INDICATORS = ("FP.CPI.TOTL.ZG", "PA.NUS.FCRF")


class SourceRetry(Retry):
    """Honor server cooldowns without keeping a pipeline run waiting indefinitely."""

    def sleep(self, response=None):
        if response is not None and response.status in (429, 503):
            delay = self.get_retry_after(response)
            if delay is not None:
                if delay > 30:
                    raise requests.exceptions.RetryError("Source requested a cooldown over 30 seconds")
                time.sleep(delay)
                return
        super().sleep(response)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def extract(parent):
    snapshot = parent / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    snapshot.mkdir(parents=True)
    manifest = []

    with requests.Session() as session:
        retry = SourceRetry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504),
                      backoff_max=8, respect_retry_after_header=False)
        session.mount("https://", HTTPAdapter(max_retries=retry))
        session.headers["User-Agent"] = "DSC620-Lebanon-Food-Prices/1.0 (academic project)"

        def get(url):
            try:
                response = session.get(url, timeout=(10, 45))
                response.raise_for_status()
                return response.content
            except requests.RequestException:
                # Report the stable URL because HDX redirects to a signed download.
                raise RuntimeError(f"HTTP request failed for {url}") from None

        def save(source, name, url, content, count):
            (snapshot / name).write_bytes(content)
            manifest.append(dict(source=source, file=name, url=url, records=count,
                                 extracted_at=datetime.now(timezone.utc).isoformat(),
                                 sha256=digest(content)))
            logging.info("Extracted %s: %s records", name, count)

        catalogue = get(CATALOGUE)
        catalogue_data = json.loads(catalogue)["result"]
        save("WFP/HDX catalogue", "hdx_catalogue.json", CATALOGUE, catalogue,
             len(catalogue_data["resources"]))
        resource, = [r for r in catalogue_data["resources"]
                     if r["name"] == "Lebanon - Food Prices" and r["format"].upper() == "CSV"]
        content = get(resource["url"])
        reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
        if not {"date", "market_id", "commodity_id", "price"}.issubset(reader.fieldnames or []):
            raise ValueError("Unexpected WFP CSV header")
        count = sum(1 for _ in reader)
        if count < 50:
            raise ValueError("WFP returned fewer than 50 observations")
        save("WFP/HDX", "wfp.csv", resource["url"], content, count)

        for indicator in INDICATORS:
            page = 1
            count = 0
            expected_pagination = None
            seen = set()
            while True:
                url = f"{WORLD_BANK}{indicator}?format=json&page={page}"
                content = get(url)
                metadata, rows = json.loads(content)
                if not isinstance(rows, list) or int(metadata["page"]) != page:
                    raise ValueError(f"Unexpected World Bank page for {indicator}")
                save("World Bank", f"wb_{indicator}_{page}.json", url, content, len(rows))
                pagination = (int(metadata["pages"]), int(metadata["total"]))
                if expected_pagination is None:
                    expected_pagination = pagination
                if pagination != expected_pagination or not rows or page > pagination[0]:
                    raise ValueError(f"World Bank pagination changed for {indicator}")
                keys = {(row["countryiso3code"], row["date"]) for row in rows}
                if keys & seen:
                    raise ValueError(f"Overlapping World Bank pages for {indicator}")
                seen.update(keys)
                count += len(rows)
                if page == pagination[0]:
                    break
                page += 1
            if count != pagination[1]:
                raise ValueError(f"Incomplete World Bank extraction for {indicator}")

    (snapshot / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return snapshot


def read_snapshot(snapshot):
    manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    listed = [entry["file"] for entry in manifest]
    present = {path.name for path in snapshot.iterdir()
               if path.is_file() and path.name != "manifest.json"}
    if len(listed) != len(set(listed)) or set(listed) != present:
        raise ValueError("Snapshot file inventory does not match the manifest")
    for entry in manifest:
        if digest((snapshot / entry["file"]).read_bytes()) != entry["sha256"]:
            raise ValueError(f"Raw file hash changed: {entry['file']}")
    macro_files = {entry["file"] for entry in manifest if entry["source"] == "World Bank"}
    for indicator in INDICATORS:
        prefix = f"wb_{indicator}_"
        first = f"{prefix}1.json"
        if first not in macro_files:
            raise ValueError(f"Snapshot is missing the first World Bank page for {indicator}")
        metadata, _ = json.loads((snapshot / first).read_bytes())
        expected = {f"{prefix}{page}.json" for page in range(1, int(metadata["pages"]) + 1)}
        actual = {name for name in macro_files if name.startswith(prefix)}
        if expected != actual:
            raise ValueError(f"Snapshot World Bank pages are incomplete or unexpected for {indicator}")
    return manifest
