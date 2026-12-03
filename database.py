from pathlib import Path

import duckdb


DATABASE_PATH = Path("data/flights.duckdb")


def get_connection():
    """Open the project database for the app's features to query.
    It opens in read-only mode, since the features only read data,
    and several parts of the app can read the file at the same time.

    Input: none.
    Output: a DuckDB connection to data/flights.duckdb.
    """
    return duckdb.connect(str(DATABASE_PATH), read_only=True)