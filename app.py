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


def count_scheduled_flights(connection, origin, start_date, end_date):
    """Count the scheduled flights from one origin in the chosen period.
    Canceled flights are included, since they were still scheduled.

    Input: a DuckDB connection, an origin code like "DFW",
    and the start and end dates of the period.
    Output: the number of scheduled flights.
    """
    return connection.execute(
        """
        SELECT COUNT(*)
        FROM flights
        WHERE origin_airport_code = ?
            AND flight_date >= ?
            AND flight_date < ?
        """,
        [origin, start_date, end_date],
    ).fetchone()[0]


def main():
    """Show the app's header, the origin and period filters,
    and the number of scheduled flights for that selection.

    Input: none.
    Output: none. Draws the page in Streamlit.
    """
    st.set_page_config(page_title="2025 Flight Reliability", layout="wide")

    st.title("2025 Flight Reliability")
    st.caption(
        "How reliable were nonstop domestic flights from ATL, DFW, JFK, "
        "LAX, and ORD in 2025? Data: Bureau of Transportation Statistics."
    )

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
    flight_count = count_scheduled_flights(
        connection, origin, start_date, end_date
    )

    st.metric("Scheduled flights", f"{flight_count:,}")


if __name__ == "__main__":
    main()