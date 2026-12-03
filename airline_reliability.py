from database import get_connection


def airline_reliability(connection, origin=None, destination=None, month=None):
    """Calculate 2025 flight counts and reliability rates by marketing airline.

    Inputs: an open DuckDB connection, optional origin and destination
    airport codes, and an optional month number (1–12).
    A filter set to None includes all available values for that filter.
    Output: a DataFrame with one row per matching airline.
    """
    return connection.execute(
        """
        SELECT
            marketing_airline_code AS airline,
            COUNT(*) AS scheduled_flights,
            COUNT(*) FILTER (WHERE was_cancelled = 1) AS cancellations,
            1.0 * cancellations / scheduled_flights AS cancellation_rate,
            COUNT(arrival_delay_signed_minutes) AS punctuality_arrivals,
            COUNT(*) FILTER (
                WHERE arrival_delay_signed_minutes <= 0
            ) AS on_time_arrivals,
            COUNT(*) FILTER (
                WHERE arrival_delay_signed_minutes > 0
                  AND arrival_delay_signed_minutes < 30
            ) AS late_under_30_arrivals,
            COUNT(*) FILTER (
                WHERE arrival_delay_signed_minutes >= 30
            ) AS late_30_plus_arrivals,
            1.0 * on_time_arrivals
                / NULLIF(punctuality_arrivals, 0) AS on_time_rate,
            1.0 * late_under_30_arrivals
                / NULLIF(punctuality_arrivals, 0) AS late_under_30_rate,
            1.0 * late_30_plus_arrivals
                / NULLIF(punctuality_arrivals, 0) AS late_30_plus_rate
        FROM flights
        WHERE flight_date >= DATE '2025-01-01'
          AND flight_date < DATE '2026-01-01'
          AND (? IS NULL OR origin_airport_code = ?)
          AND (? IS NULL OR destination_airport_code = ?)
          AND (? IS NULL OR MONTH(flight_date) = ?)
        GROUP BY marketing_airline_code
        ORDER BY scheduled_flights DESC
        """,
        [origin, origin, destination, destination, month, month],
    ).df()


if __name__ == "__main__":
    with get_connection() as connection:
        results = airline_reliability(connection)

    print(results.to_string(index=False))
    print(f"\nTotal scheduled flights: {results['scheduled_flights'].sum():,}")
