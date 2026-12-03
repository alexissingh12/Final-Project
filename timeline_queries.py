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
DAY_FLIGHTS = """
WITH selected_flights AS (
    SELECT
        *,
        CASE
            WHEN scheduled_departure_time IS NULL THEN 'Unknown'
            WHEN scheduled_departure_time < 600 THEN 'Before 6 a.m.'
            WHEN scheduled_departure_time < 1200 THEN '6 a.m.–noon'
            WHEN scheduled_departure_time < 1800 THEN 'Noon–6 p.m.'
            ELSE '6 p.m. onward'
        END AS departure_window
    FROM flights
    WHERE origin_airport_code = ?
      AND flight_date = CAST(? AS DATE)
      AND (? IS NULL OR destination_airport_code = ?)
      AND (? IS NULL OR marketing_airline_code = ?)
)
"""

DAY_COUNTS = """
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
"""


def _day_parameters(origin, flight_date, destination, airline):
    """Return exact-day filter values in SQL placeholder order."""
    return [
        origin,
        flight_date,
        destination,
        destination,
        airline,
        airline,
    ]


def get_day_summary(
    connection,
    origin,
    flight_date,
    destination=None,
    airline=None,
):
    """Return one summary row for an origin and exact date.

    Optional destination and airline codes narrow the selection.
    Empty selections return zero counts and missing rates.
    """
    query = (
        DAY_FLIGHTS
        + "SELECT "
        + DAY_COUNTS
        + "FROM selected_flights;"
    )

    parameters = _day_parameters(
        origin,
        flight_date,
        destination,
        airline,
    )

    return connection.execute(query, parameters).df()


def get_day_breakdown(
    connection,
    origin,
    flight_date,
    group_by="airline",
    destination=None,
    airline=None,
):
    """Return daily counts and rates by a supported grouping.

    Inputs: connection, origin, date, optional filters, and a grouping
    of 'airline', 'destination', or 'departure_window'.
    Output: a DataFrame with one row per matching category.
    """
    group_columns = {
        "airline": "marketing_airline_code",
        "destination": "destination_airport_code",
        "departure_window": "departure_window",
    }

    if group_by not in group_columns:
        raise ValueError(
            "group_by must be airline, destination, or departure_window."
        )

    column = group_columns[group_by]

    ordering = """
    ORDER BY category NULLS LAST;
    """

    if group_by == "departure_window":
        ordering = """
        ORDER BY
            CASE category
                WHEN 'Before 6 a.m.' THEN 0
                WHEN '6 a.m.–noon' THEN 1
                WHEN 'Noon–6 p.m.' THEN 2
                WHEN '6 p.m. onward' THEN 3
                ELSE 4
            END;
        """

    # The grouping column comes only from the fixed mapping above.
    query = (
        DAY_FLIGHTS
        + "SELECT "
        + column
        + " AS category, "
        + DAY_COUNTS
        + "FROM selected_flights GROUP BY category "
        + ordering
    )

    parameters = _day_parameters(
        origin,
        flight_date,
        destination,
        airline,
    )

    return connection.execute(query, parameters).df()


