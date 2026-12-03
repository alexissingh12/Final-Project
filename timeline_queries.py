"""Query daily flight reliability using the shared project database."""


def get_timeline(
    connection,
    origin,
    start_date,
    end_date,
    destination=None,
    airline=None,
):
    """Return daily counts and percentage rates for the selected flights.

    Inputs: a connection, origin, start date, exclusive end date,
    and optional destination and marketing airline codes.
    Output: a DataFrame with one row per matching date.
    Rates are NULL when their denominator is zero.
    """
    query = """
    SELECT
        flight_date,
        COUNT(*) AS scheduled_flights,
        COUNT(
            CASE WHEN was_cancelled = 1 THEN 1 END
        ) AS cancelled_flights,
        100.0 * COUNT(
            CASE WHEN was_cancelled = 1 THEN 1 END
        ) / NULLIF(COUNT(*), 0) AS cancellation_rate,
        COUNT(arrival_delay_minutes) AS recorded_arrivals,
        COUNT(
            CASE WHEN arrival_delay_minutes >= 30 THEN 1 END
        ) AS long_delays,
        100.0 * COUNT(
            CASE WHEN arrival_delay_minutes >= 30 THEN 1 END
        ) / NULLIF(
            COUNT(arrival_delay_minutes), 0
        ) AS long_delay_rate
    FROM flights
    WHERE origin_airport_code = ?
      AND flight_date >= CAST(? AS DATE)
      AND flight_date < CAST(? AS DATE)
      AND (? IS NULL OR destination_airport_code = ?)
      AND (? IS NULL OR marketing_airline_code = ?)
    GROUP BY flight_date
    ORDER BY flight_date;
    """

    parameters = [
        origin,
        start_date,
        end_date,
        destination,
        destination,
        airline,
        airline,
    ]

    return connection.execute(query, parameters).df()

