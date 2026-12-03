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
    # OurAirports lists Palm Beach International (ident KPBI) under the
    # code DJT, but the BTS flight data uses PBI, so we use PBI for it.
    
    connection.execute(
        """
        CREATE OR REPLACE TABLE airports AS
        SELECT
            CASE WHEN ident = 'KPBI' THEN 'PBI' ELSE iata_code END
                AS airport_code,
            name AS airport_name,
            municipality AS city,
            latitude_deg AS latitude,
            longitude_deg AS longitude
        FROM read_csv(?, header = true)
        WHERE scheduled_service = 'yes'
            AND (
                ident = 'KPBI'
                OR iata_code IN (
                    SELECT origin_airport_code FROM flights
                    UNION
                    SELECT destination_airport_code FROM flights
                )
            )
        """,
        [str(AIRPORTS_CSV)],
    )

def check_database(connection):
    """Print checks that the database matches what the team expects:
    1,344,586 flights, 5 origin airports, 12 months, no duplicate
    airport codes, and coordinates for every destination.

    Input: an open DuckDB connection.
    Output: none. Prints the result of each check.
    """
    flight_count = connection.execute(
        "SELECT COUNT(*) FROM flights"
    ).fetchone()[0]
    print(f"Flights: {flight_count:,} (expected 1,344,586)")

    origin_count = connection.execute(
        "SELECT COUNT(DISTINCT origin_airport_code) FROM flights"
    ).fetchone()[0]
    print(f"Origin airports: {origin_count} (expected 5)")

    month_count = connection.execute(
        "SELECT COUNT(DISTINCT MONTH(flight_date)) FROM flights"
    ).fetchone()[0]
    print(f"Months: {month_count} (expected 12)")

    duplicate_count = connection.execute(
        "SELECT COUNT(*) - COUNT(DISTINCT airport_code) FROM airports"
    ).fetchone()[0]
    print(f"Duplicate airport codes: {duplicate_count} (expected 0)")

    joined_count = connection.execute(
        """
        SELECT COUNT(*)
        FROM flights
        LEFT JOIN airports
            ON flights.destination_airport_code = airports.airport_code
        """
    ).fetchone()[0]
    print(f"Flights after joining airports: {joined_count:,} (expected 1,344,586)")

    missing = connection.execute(
        """
        SELECT DISTINCT destination_airport_code
        FROM flights
        WHERE destination_airport_code NOT IN (
            SELECT airport_code FROM airports
        )
        ORDER BY destination_airport_code
        """
    ).fetchall()
    print(f"Destinations missing coordinates: {len(missing)}")
    for row in missing:
        print(f"  {row[0]}")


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

    check_database(connection)

    connection.close()


if __name__ == "__main__":
    main()