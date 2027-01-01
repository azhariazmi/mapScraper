#!/usr/bin/env python3
"""Convert MapScraper CSV output and import it as a draft batch."""

import argparse
import csv
import json
import os
import sys
from pathlib import Path

import requests


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_file")
    parser.add_argument("--source-query", required=True)
    parser.add_argument("--api-url", required=True)
    args = parser.parse_args()

    secret = os.environ.get("MAPSCRAPER_IMPORT_SECRET", "").strip()

    if len(secret) < 32:
        print("ERROR: MAPSCRAPER_IMPORT_SECRET is missing or too short.")
        return 2

    path = Path(args.csv_file)

    if not path.is_file():
        print(f"ERROR: CSV file not found: {path}")
        return 2

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            print("ERROR: CSV has no header.")
            return 2

        records = []

        for row in reader:
            record = {
                str(key): (value or "").strip()
                for key, value in row.items()
                if key is not None
            }

            if any(record.values()):
                records.append(record)

    if not records:
        print("ERROR: No scraper results to import.")
        return 1

    if len(records) > 5000:
        print("ERROR: Maximum import limit is 5,000 records.")
        return 2

    payload = {
        "source_query": args.source_query,
        "records": records
    }

    endpoint = args.api_url.rstrip("?&")
    separator = "&" if "?" in endpoint else "?"
    endpoint += separator + "action=import-draft"

    print(f"Importing {len(records)} records...")

    response = requests.post(
        endpoint,
        headers={
            "Content-Type": "application/json",
            "X-Import-Secret": secret
        },
        data=json.dumps(payload, ensure_ascii=False),
        timeout=120
    )

    try:
        result = response.json()
    except ValueError:
        print("ERROR: API returned an invalid response.")
        print(response.text[:1000])
        return 1

    if response.status_code != 200 or not result.get("ok"):
        print("ERROR: Import failed.")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1

    batch = result.get("batch", {})

    print("SUCCESS: Draft imported.")
    print(f"Batch ID: {batch.get('id')}")
    print(f"Records: {batch.get('total_records')}")
    print(f"Status: {batch.get('status')}")

    return 0


if __name__ == "__main__":
    sys.exit(main())