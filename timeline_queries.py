"""Query flight timelines, daily summaries, breakdowns, and flight records."""


def get_timeline(
    connection,
    origin,
    start_date,
    end_date,
    destination=None,
    airline=None,
):
    """Take flight filters and return daily counts and percentage rates.

    The start date is included; the end date is excluded.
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
    WHERE (? IS NULL OR origin_airport_code = ?)
      AND flight_date >= CAST(? AS DATE)
      AND flight_date < CAST(? AS DATE)
      AND (? IS NULL OR destination_airport_code = ?)
      AND (? IS NULL OR marketing_airline_code = ?)
    GROUP BY flight_date
    ORDER BY flight_date;
    """

    parameters = [
        origin,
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
    WHERE (? IS NULL OR origin_airport_code = ?)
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
    """Take day filters and return their values in SQL placeholder order."""
    return [
        origin,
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
    """Take an origin, date, and optional filters; return one summary row."""
    query = DAY_FLIGHTS + "SELECT " + DAY_COUNTS + "FROM selected_flights;"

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
    """Take day filters and a grouping; return counts and rates per group.

    Group by airline, destination, or departure_window.
    """
    group_columns = {
        "airline": "marketing_airline_code",
        "destination": "destination_airport_code",
        "departure_window": "departure_window",
    }

    if group_by not in group_columns:
        raise ValueError("group_by must be airline, destination, or departure_window.")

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

    # Only predefined column names are inserted into SQL.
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


def get_day_flights(
    connection,
    origin,
    flight_date,
    destination=None,
    airline=None,
):
    """Take day filters and return flights sorted by scheduled departure.

    Include outcomes, cancellation reasons, and fields for checking totals.
    """
    query = DAY_FLIGHTS + """
    SELECT
        flight_date,
        origin_airport_code AS origin,
        marketing_airline_code AS airline,
        marketing_flight_number AS flight_number,
        destination_airport_code AS destination,
        scheduled_departure_time,
        CASE
            WHEN scheduled_departure_time IS NULL THEN NULL
            ELSE
                LPAD(
                    CAST(scheduled_departure_time // 100 AS VARCHAR),
                    2,
                    '0'
                )
                || ':' ||
                LPAD(
                    CAST(scheduled_departure_time % 100 AS VARCHAR),
                    2,
                    '0'
                )
        END AS scheduled_departure_local,
        CASE
            WHEN was_cancelled = 1 THEN 'Cancelled'
            WHEN was_diverted = 1 THEN 'Diverted'
            WHEN arrival_delay_signed_minutes IS NULL
                THEN 'Arrival outcome unavailable'
            WHEN arrival_delay_signed_minutes <= 0
                THEN 'By scheduled arrival time'
            WHEN arrival_delay_signed_minutes < 30
                THEN '1–29 minutes late'
            ELSE '30+ minutes late'
        END AS outcome,
        CASE
            WHEN was_cancelled = 1 THEN
                COALESCE(
                    NULLIF(TRIM(cancellation_reason), ''),
                    'Reason not recorded'
                )
            ELSE NULL
        END AS cancellation_reason,
        was_cancelled,
        was_diverted,
        arrival_delay_minutes,
        arrival_delay_signed_minutes
    FROM selected_flights
    ORDER BY
        scheduled_departure_time NULLS LAST,
        airline,
        flight_number,
        destination;
    """

    parameters = _day_parameters(
        origin,
        flight_date,
        destination,
        airline,
    )

    return connection.execute(query, parameters).df()
