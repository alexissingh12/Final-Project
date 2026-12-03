from pathlib import Path

import duckdb
import requests


FLIGHTS_CSV = Path("data/clean/flights_2025.csv")
AIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
AIRPORTS_CSV = Path("data/raw/airports.csv")
DATABASE_PATH = Path("data/flights.duckdb")


def load_flights(connection):
    """Load the cleaned flights CSV into a table called flights.
    Each row is one scheduled flight. Setting the column types makes
    flight_date a real date and the cancelled/diverted columns integers,
    so the team's SQL can filter and calculate rates correctly.

    Input: an open DuckDB connection.
    Output: none. Creates or replaces the flights table.
    """
    connection.execute(
        """
        CREATE OR REPLACE TABLE flights AS
        SELECT *
        FROM read_csv(
            ?,
            header = true,
            columns = {
                'flight_date': 'DATE',
                'origin_airport_code': 'VARCHAR',
                'origin_city_name': 'VARCHAR',
                'destination_airport_code': 'VARCHAR',
                'destination_city_name': 'VARCHAR',
                'marketing_airline_code': 'VARCHAR',
                'marketing_flight_number': 'INTEGER',
                'scheduled_departure_time': 'INTEGER',
                'scheduled_arrival_time': 'INTEGER',
                'was_cancelled': 'INTEGER',
                'cancellation_reason': 'VARCHAR',
                'was_diverted': 'INTEGER',
                'departure_delay_minutes': 'DOUBLE',
                'arrival_delay_signed_minutes': 'DOUBLE',
                'arrival_delay_minutes': 'DOUBLE',
                'scheduled_elapsed_minutes': 'DOUBLE',
                'actual_elapsed_minutes': 'DOUBLE',
                'distance_miles': 'DOUBLE'
            }
        )
        """,
        [str(FLIGHTS_CSV)],
    )


def download_airports():
    """Download the OurAirports airport list, unless we already have it.
    The flights data has airport codes, but it does not have coordinates.
    The map needs latitude and longitude to place each destination,
    so we match the coordinates from this list.

    Input: none.
    Output: none. Saves the file to data/raw/airports.csv.
    """
    if AIRPORTS_CSV.exists():
        return

    AIRPORTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(AIRPORTS_URL, timeout=60)
    response.raise_for_status()
    AIRPORTS_CSV.write_bytes(response.content)


def load_airports(connection):
    """Load one row per airport that appears in the flights table,
    with its name, city, latitude, and longitude for the map.
    Only airports with scheduled service are kept, since closed
    airports can reuse the same code and would create duplicates.

    Input: an open DuckDB connection.
    Output: none. Creates or replaces the airports table.
    """
    connection.execute(
        """
        CREATE OR REPLACE TABLE airports AS
        SELECT
            iata_code AS airport_code,
            name AS airport_name,
            municipality AS city,
            latitude_deg AS latitude,
            longitude_deg AS longitude
        FROM read_csv(?, header = true)
        WHERE scheduled_service = 'yes'
            AND iata_code IN (
                SELECT origin_airport_code FROM flights
                UNION
                SELECT destination_airport_code FROM flights
            )
        """,
        [str(AIRPORTS_CSV)],
    )


def main():
    """Build the project database: the flights table from the cleaned
    CSV and the airports table from OurAirports. Running it again
    rebuilds both tables, so the results are always the same.

    Input: none.
    Output: none. Writes data/flights.duckdb and prints row counts.
    """
    connection = duckdb.connect(str(DATABASE_PATH))
    load_flights(connection)

    download_airports()
    load_airports(connection)

    row_count = connection.execute("SELECT COUNT(*) FROM flights").fetchone()[0]
    print(f"flights table: {row_count:,} rows")

    airport_count = connection.execute("SELECT COUNT(*) FROM airports").fetchone()[0]
    print(f"airports table: {airport_count:,} rows")

    connection.close()

if __name__ == "__main__":
    main()