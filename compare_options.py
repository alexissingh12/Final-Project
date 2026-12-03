COMPARISON_QUERY = """
WITH selected_option AS (
    SELECT
        CAST(? AS VARCHAR) AS origin_code,
        CAST(? AS VARCHAR) AS destination_code,
        CAST(? AS VARCHAR) AS airline_code,
        CAST(? AS DATE) AS proposed_date,
        CAST(? AS INTEGER) AS proposed_departure_time
),
matches AS (
    SELECT f.*
    FROM flights AS f
    CROSS JOIN selected_option AS o
    WHERE f.origin_airport_code = o.origin_code
      AND f.destination_airport_code = o.destination_code
      AND f.marketing_airline_code = o.airline_code
      AND EXTRACT(YEAR FROM f.flight_date) = 2025
      AND EXTRACT(MONTH FROM f.flight_date)
          = EXTRACT(MONTH FROM o.proposed_date)
      AND CASE
          WHEN o.proposed_departure_time < 600
              THEN f.scheduled_departure_time < 600
          WHEN o.proposed_departure_time < 1200
              THEN f.scheduled_departure_time >= 600
               AND f.scheduled_departure_time < 1200
          WHEN o.proposed_departure_time < 1800
              THEN f.scheduled_departure_time >= 1200
               AND f.scheduled_departure_time < 1800
          ELSE f.scheduled_departure_time >= 1800
      END
)
SELECT
    COUNT(*) AS scheduled_flights,
    COUNT(*) FILTER (WHERE was_cancelled = 1) AS cancellations,
    COUNT(arrival_delay_minutes) AS recorded_arrivals,
    COUNT(*) FILTER (WHERE arrival_delay_minutes >= 30) AS long_delays,
    COUNT(*) FILTER (WHERE was_cancelled = 1)
        * 1.0 / NULLIF(COUNT(*), 0) AS cancellation_rate,
    COUNT(*) FILTER (WHERE arrival_delay_minutes >= 30)
        * 1.0 / NULLIF(COUNT(arrival_delay_minutes), 0)
        AS long_delay_rate
FROM matches
"""

SUMMARY_COLUMNS = (
    "scheduled_flights",
    "cancellations",
    "recorded_arrivals",
    "long_delays",
    "cancellation_rate",
    "long_delay_rate",
)


def get_comparable_flight_summary(
    connection,
    origin_code,
    destination_code,
    airline_code,
    proposed_date,
    proposed_departure_time,
):
    """Return counts and rates for flights comparable to one proposed option.

    Inputs: a DuckDB connection, route and airline codes, proposed date,
    and departure time as an integer in HHMM format.
    Output: a dictionary of counts and rates. A rate is None if its
    denominator is zero.
    """
    row = connection.execute(
        COMPARISON_QUERY,
        [
            origin_code,
            destination_code,
            airline_code,
            proposed_date,
            proposed_departure_time,
        ],
    ).fetchone()

    return dict(zip(SUMMARY_COLUMNS, row))

