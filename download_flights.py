from pathlib import Path

import requests


YEAR = 2025
RAW_DATA_DIR = Path("data/raw")
BASE_URL = "https://www.transtats.bts.gov/PREZIP/"
FILE_PREFIX = "On_Time_Marketing_Carrier_On_Time_Performance_Beginning_January_2018"


def download_month(month):
    """Download each month's BTS ZIP file for 2025, unless we already have it."""
    destination = RAW_DATA_DIR / f"{YEAR}-{month:02d}.zip"

    if destination.exists():
        print(f"{destination.name}: already downloaded")
        return

    url = f"{BASE_URL}{FILE_PREFIX}_{YEAR}_{month}.zip"
    print(f"{destination.name}: downloading")

    response = requests.get(url, timeout=60)
    response.raise_for_status()
    destination.write_bytes(response.content)


def main():
    """Download all 12 monthly ZIP files into the raw data folder."""
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    for month in range(1, 13):
        download_month(month)

    print("Done downloading.")


if __name__ == "__main__":
    main()
