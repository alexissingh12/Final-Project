from pathlib import Path

import duckdb


FLIGHTS_CSV = Path("data/clean/flights_2025.csv")
DATABASE_PATH = Path("data/flights.duckdb")

def load_flights(connection):
    """First load the cleaned flights CSV into a table called flights.
    Input: an open DuckDB connection.
    Output: none. This creates replaces the flights table.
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


def main():
    """Build the DuckDB database from the cleaned flights CSV."""
    connection = duckdb.connect(str(DATABASE_PATH))
    load_flights(connection)

    row_count = connection.execute("SELECT COUNT(*) FROM flights").fetchone()[0]
    print(f"flights table: {row_count:,} rows")

    connection.close()


if __name__ == "__main__":
    main()