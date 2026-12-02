from pathlib import Path
from zipfile import BadZipFile, ZipFile

import requests


YEAR = 2025
RAW_DIR = Path("data/raw")
BASE_URL = "https://www.transtats.bts.gov/PREZIP/"
FILE_PREFIX = "On_Time_Marketing_Carrier_On_Time_Performance_Beginning_January_2018"


def check_zip(path):
    """Check that the ZIP at path contains one nonempty CSV."""
    with ZipFile(path) as archive:
        csv_files = [
            entry
            for entry in archive.infolist()
            if entry.filename.lower().endswith(".csv") and entry.file_size > 0
        ]

    if len(csv_files) != 1:
        raise ValueError("Expected one nonempty CSV inside the ZIP.")


def download_month(month):
    """Download one month, or reuse a ZIP that already passes the check."""
    destination = RAW_DIR / f"{YEAR}-{month:02d}.zip"

    if destination.exists():
        check_zip(destination)
        print(f"{destination.name}: already downloaded")
        return

    filename = f"{FILE_PREFIX}_{YEAR}_{month}.zip"
    url = BASE_URL + filename
    temporary_path = destination.with_suffix(".zip.part")

    print(f"{destination.name}: downloading", flush=True)

    try:
        with requests.get(url, timeout=60, stream=True) as response:
            response.raise_for_status()

            with temporary_path.open("wb") as output:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    output.write(chunk)

        check_zip(temporary_path)
        temporary_path.replace(destination)
    finally:
        temporary_path.unlink(missing_ok=True)

    print(f"{destination.name}: ready")


def main():
    """Collect the 12 monthly ZIPs and report any months that failed."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    failed_months = []

    for month in range(1, 13):
        try:
            download_month(month)
        except (requests.RequestException, OSError, BadZipFile, ValueError) as error:
            month_label = f"{YEAR}-{month:02d}"
            print(f"{month_label}: {error}")
            failed_months.append(month_label)

    print(f"\n{12 - len(failed_months)} of 12 months ready.")

    if failed_months:
        raise SystemExit(f"Still needed: {', '.join(failed_months)}")


if __name__ == "__main__":
    main()
