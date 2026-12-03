from datetime import date

import streamlit as st

from database import get_connection


ORIGINS = {
    "ATL": "Atlanta",
    "DFW": "Dallas/Fort Worth",
    "JFK": "New York (JFK)",
    "LAX": "Los Angeles",
    "ORD": "Chicago (O'Hare)",
}
MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
PERIODS = ["All of 2025"] + MONTHS


def get_period_dates(period):
    """Turn the period choice into a start date and an end date.
    The end date is the first day after the period, so every query
    can filter with flight_date >= start_date AND flight_date < end_date.

    Input: "All of 2025" or a month name, like "January".
    Output: a start date and an end date.
    """
    if period == "All of 2025":
        return date(2025, 1, 1), date(2026, 1, 1)

    month = MONTHS.index(period) + 1
    start_date = date(2025, month, 1)

    if month == 12:
        end_date = date(2026, 1, 1)
    else:
        end_date = date(2025, month + 1, 1)

    return start_date, end_date


def format_origin(code):
    """Show an origin code with its city in the dropdown.

    Input: an origin code, like "DFW".
    Output: a label, like "DFW – Dallas/Fort Worth".
    """
    return f"{code} – {ORIGINS[code]}"


def format_rate(rate):
    """Show a rate as a percent, or "No data" when it can't be calculated.

    Input: a percent like 1.42, or None.
    Output: text like "1.4%" or "No data".
    """
    if rate is None:
        return "No data"
    return f"{rate:.1f}%"


def get_origin_summary(connection, origin, start_date, end_date):
    """Get the summary numbers for one origin in the chosen period:
    scheduled flights, number of destinations, cancellation rate,
    and 30+ minute arrival delay rate (rates are percents).

    Input: a DuckDB connection, an origin code like "DFW",
    and the start and end dates of the period.
    Output: the four numbers, in that order. A rate is None
    if there are no flights to calculate it from.
    """
    return connection.execute(
        """
        SELECT
            COUNT(*) AS scheduled_flights,
            COUNT(DISTINCT destination_airport_code) AS destinations,
            100.0 * SUM(was_cancelled) / COUNT(*) AS cancellation_rate,
            CASE
                WHEN COUNT(arrival_delay_minutes) = 0 THEN NULL
                ELSE 100.0
                    * SUM(CASE WHEN arrival_delay_minutes >= 30 THEN 1 ELSE 0 END)
                    / COUNT(arrival_delay_minutes)
            END AS long_delay_rate
        FROM flights
        WHERE origin_airport_code = ?
            AND flight_date >= ?
            AND flight_date < ?
        """,
        [origin, start_date, end_date],
    ).fetchone()


def main():
    """Show the app's header, the origin and period filters,
    and summary cards for the chosen origin and period.

    Input: none.
    Output: none. Draws the page in Streamlit.
    """
    
    st.markdown("### Will your flight take off on time?")
    st.caption(
        "**Flight Reliability Check** · Before you book, see how flights "
        "from five of the busiest U.S. hubs performed in 2025: how often "
        "they were canceled, how often they arrived 30+ minutes late, "
        "and which routes ran smoothly."
    )
    

    with st.container(border=True):
        origin_column, period_column = st.columns(2)
        origin = origin_column.selectbox(
            "Origin airport",
            list(ORIGINS),
            index=1,
            format_func=format_origin,
        )
        period = period_column.selectbox("Period", PERIODS, index=1)

    start_date, end_date = get_period_dates(period)

    connection = get_connection()
    scheduled_flights, destinations, cancellation_rate, long_delay_rate = (
        get_origin_summary(connection, origin, start_date, end_date)
    )

    flights_card, destinations_card, cancel_card, delay_card = st.columns(4)
    flights_card.metric(
        "Scheduled flights",
        f"{scheduled_flights:,}",
        help="All scheduled flights, including canceled ones.",
        border=True,
    )
    destinations_card.metric(
        "Destinations",
        destinations,
        help="Airports with at least one nonstop flight from this origin.",
        border=True,
    )
    cancel_card.metric(
        "Cancellation rate",
        format_rate(cancellation_rate),
        help="Canceled flights ÷ all scheduled flights.",
        border=True,
    )
    delay_card.metric(
        "30+ min delay rate",
        format_rate(long_delay_rate),
        help=(
            "Flights arriving 30+ minutes late ÷ flights "
            "with a recorded arrival delay."
        ),
        border=True,
    )

    st.caption("Data Source: Bureau of Transportation Statistics.")

    connection.close()


if __name__ == "__main__":
    main()