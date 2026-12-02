from pathlib import Path
from zipfile import ZipFile

import pandas as pd


YEAR = 2025
ORIGINS = ["LAX", "JFK", "DFW", "ORD", "ATL"]
RAW_DATA_DIR = Path("data/raw")
OUTPUT_PATH = Path("data/clean/flights_2025.csv")

COLUMN_NAMES = {
    "FlightDate": "flight_date",
    "Origin": "origin_airport_code",
    "OriginCityName": "origin_city_name",
    "Dest": "destination_airport_code",
    "DestCityName": "destination_city_name",
    "Marketing_Airline_Network": "marketing_airline_code",
    "Flight_Number_Marketing_Airline": "marketing_flight_number",
    "CRSDepTime": "scheduled_departure_time",
    "CRSArrTime": "scheduled_arrival_time",
    "Cancelled": "was_cancelled",
    "CancellationCode": "cancellation_reason",
    "Diverted": "was_diverted",
    "DepDelayMinutes": "departure_delay_minutes",
    "ArrDelay": "arrival_delay_signed_minutes",
    "ArrDelayMinutes": "arrival_delay_minutes",
    "CRSElapsedTime": "scheduled_elapsed_minutes",
    "ActualElapsedTime": "actual_elapsed_minutes",
    "Distance": "distance_miles",
}

COLUMNS_TO_KEEP = list(COLUMN_NAMES.keys())

CANCELLATION_REASONS = {
    "A": "Air carrier",
    "B": "Extreme weather",
    "C": "National Aviation System",
    "D": "Security",
}


def clean_month(month):
    """Read one month of flights, keep only origin airports, and rename columns."""
    zip_path = RAW_DATA_DIR / f"{YEAR}-{month:02d}.zip"

    # Each BTS ZIP also contains a README, so open the CSV by name.
    csv_name = (
        "On_Time_Marketing_Carrier_On_Time_Performance_"
        f"(Beginning_January_2018)_{YEAR}_{month}.csv"
    )

    with ZipFile(zip_path) as archive:
        with archive.open(csv_name) as csv_file:
            flights = pd.read_csv(
                csv_file,
                usecols=COLUMNS_TO_KEEP,
                dtype={"CancellationCode": "string"},
            )

    flights = flights.loc[flights["Origin"].isin(ORIGINS), COLUMNS_TO_KEEP]
    return flights.rename(columns=COLUMN_NAMES)


def main():
    """Combine all 12 months and save the flights to one CSV."""
    monthly_flights = []

    for month in range(1, 13):
        flights = clean_month(month)
        monthly_flights.append(flights)
        print(f"{YEAR}-{month:02d}: kept {len(flights):,} flights")

    combined = pd.concat(monthly_flights, ignore_index=True)

    # Make the cancelled and diverted indicators integers.
    combined["was_cancelled"] = combined["was_cancelled"].astype(int)
    combined["was_diverted"] = combined["was_diverted"].astype(int)

    # Replace the cancellation codes with their written-out reasons.
    combined["cancellation_reason"] = combined["cancellation_reason"].map(
        CANCELLATION_REASONS
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved {len(combined):,} flights to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
