from database import get_connection


def airline_reliability(connection):
    """Calculate 2025 flight counts and reliability rates for each
    marketing airline across all five origins.

    Input: an open DuckDB connection.
    Output: a DataFrame with one row per airline.
    """
    return connection.execute(
        """
        SELECT
            marketing_airline_code AS airline,
            COUNT(*) AS scheduled_flights,
            SUM(was_cancelled) AS cancellations,
            COUNT(arrival_delay_minutes) AS recorded_arrivals,
            COUNT(*) FILTER (WHERE arrival_delay_minutes >= 30) AS long_delays,
            1.0 * SUM(was_cancelled) / COUNT(*) AS cancellation_rate,
            1.0 * COUNT(*) FILTER (WHERE arrival_delay_minutes >= 30)
                / NULLIF(COUNT(arrival_delay_minutes), 0) AS long_delay_rate
        FROM flights
        GROUP BY marketing_airline_code
        ORDER BY scheduled_flights DESC
        """
    ).df()


if __name__ == "__main__":
    with get_connection() as connection:
        results = airline_reliability(connection)

    print(results.to_string(index=False))
    print(f"\nTotal scheduled flights: {results['scheduled_flights'].sum():,}")
