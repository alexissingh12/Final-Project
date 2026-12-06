from datetime import date
from display_labels import ORIGIN_CITIES

import plotly.express as px
import streamlit as st

from airline_reliability_interactive_element import display_airline_reliability
from compare_options import get_comparable_flight_summary
from compare_options_view import render_compare_options
from database import get_connection
from departure_window_view import show_departure_window_view
from timeline_view import format_airline, render_explore_day, render_timeline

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


def get_period_month(period):
    """Turn the period choice into a month number, for views that
    filter by month instead of by start and end dates.

    Input: "All of 2025" or a month name, like "January".
    Output: None for "All of 2025", otherwise a number from 1 to 12.
    """
    if period == "All of 2025":
        return None
    return MONTHS.index(period) + 1


def format_origin(code):
    """Show an origin code with its city in the dropdown.

    Input: an origin code, like "DFW".
    Output: a label, like "DFW – Dallas/Fort Worth".
    """
    return f"{code} – {ORIGIN_CITIES[code]}"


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


def get_destination_summary(connection, origin, start_date, end_date):
    """Get one row per destination served from the origin in the period,
    with its city, coordinates, scheduled flights, cancellation rate,
    and 30+ minute arrival delay rate (rates are percents).

    Input: a DuckDB connection, an origin code like "DFW",
    and the start and end dates of the period.
    Output: a DataFrame with one row per destination,
    busiest destinations first.
    """
    return connection.execute(
        """
        SELECT
            flights.destination_airport_code AS destination,
            airports.city,
            airports.latitude,
            airports.longitude,
            COUNT(*) AS scheduled_flights,
            100.0 * SUM(flights.was_cancelled) / COUNT(*) AS cancellation_rate,
            CASE
                WHEN COUNT(flights.arrival_delay_minutes) = 0 THEN NULL
                ELSE 100.0
                    * SUM(
                        CASE WHEN flights.arrival_delay_minutes >= 30
                        THEN 1 ELSE 0 END
                    )
                    / COUNT(flights.arrival_delay_minutes)
            END AS long_delay_rate
        FROM flights
        JOIN airports
            ON flights.destination_airport_code = airports.airport_code
        WHERE flights.origin_airport_code = ?
            AND flights.flight_date >= ?
            AND flights.flight_date < ?
        GROUP BY
            flights.destination_airport_code,
            airports.city,
            airports.latitude,
            airports.longitude
        ORDER BY scheduled_flights DESC, destination
        """,
        [origin, start_date, end_date],
    ).df()


def get_route_airlines(connection, origin, destination, start_date, end_date):
    """Get the airlines that flew from the origin in the period, on the
    chosen destination if there is one.

    Input: a DuckDB connection, an origin code like "DFW", a destination
    code like "DEN" or None for all destinations, and the start and end
    dates of the period.
    Output: a list of marketing airline codes, like ["AA", "DL"].
    """
    rows = connection.execute(
        """
        SELECT DISTINCT marketing_airline_code
        FROM flights
        WHERE (? IS NULL OR origin_airport_code = ?)
            AND (? IS NULL OR destination_airport_code = ?)
            AND flight_date >= ?
            AND flight_date < ?
        ORDER BY marketing_airline_code
        """,
        [origin, origin, destination, destination, start_date, end_date],
    ).fetchall()

    airline_codes = []
    for row in rows:
        airline_codes.append(row[0])
    return airline_codes


def make_destination_map(destination_table, average_delay_rate):
    """Draw a U.S. map with one dot per destination. Bigger dots mean
    more scheduled flights, and redder dots mean a higher 30+ minute
    delay rate.

    Input: the DataFrame from get_destination_summary and the origin's
    overall 30+ minute delay rate. The color scale is centered on that
    rate, up to 10 points on each side, or 0% to 30% if it's missing.
    Output: a Plotly figure.
    """
    if average_delay_rate is None or average_delay_rate == 0:
        lowest_color = 0
        highest_color = 30
    else:
        spread = min(average_delay_rate, 10)
        lowest_color = average_delay_rate - spread
        highest_color = average_delay_rate + spread

    figure = px.scatter_geo(
        destination_table,
        lat="latitude",
        lon="longitude",
        size="scheduled_flights",
        color="long_delay_rate",
        custom_data=[
            "destination",
            "city",
            "scheduled_flights",
            "cancellation_rate",
            "long_delay_rate",
        ],
        labels={
            "destination": "Airport",
            "scheduled_flights": "Scheduled flights",
            "cancellation_rate": "Cancellation rate (%)",
            "long_delay_rate": "30+ min delay rate (%)",
        },
        scope="usa",
        color_continuous_scale=["#16a34a", "#f59e0b", "#dc2626"],
        size_max=25,
        range_color=[lowest_color, highest_color],
        height=420,
    )
    figure.update_traces(
        marker_line_color="white",
        marker_line_width=0.8,
        hovertemplate=(
            "<b>%{customdata[0]} – %{customdata[1]}</b><br>"
            "Scheduled Flights: %{customdata[2]:,.0f}<br>"
            "Cancellation Rate: %{customdata[3]:.1f}%<br>"
            "30+ Minute Arrival Delay Rate: %{customdata[4]:.1f}%"
            "<extra></extra>"
        ),
    )
    figure.update_geos(
        showland=True,
        landcolor="#ffffff",
        subunitcolor="#94a3b8",
        subunitwidth=0.8,
        countrycolor="#94a3b8",
        countrywidth=0.8,
        coastlinecolor="#94a3b8",
        showlakes=False,
    )

    figure.update_layout(
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        paper_bgcolor="rgba(0, 0, 0, 0)",
        geo_bgcolor="rgba(0, 0, 0, 0)",
        coloraxis_colorbar={
            "title": "30+ min<br>delay rate",
            "ticksuffix": "%",
            "len": 0.6,
            "thickness": 12,
        },
    )
    return figure


def select_analysis_filters(connection, airport_labels, key_prefix):
    """Return the origin, destination, and period selected in one tab."""
    origin_column, destination_column, period_column = st.columns(3)

    origin = origin_column.selectbox(
        "Origin",
        [None] + list(ORIGIN_CITIES),
        format_func=lambda code: (
            "All five origin airports" if code is None else format_origin(code)
        ),
        key=f"{key_prefix}_origin",
        placeholder="All five origin airports",
    )

    route_start, route_end = get_period_dates("All of 2025")
    rows = connection.execute(
        """
        SELECT DISTINCT destination_airport_code
        FROM flights
        WHERE (? IS NULL OR origin_airport_code = ?)
          AND flight_date >= ?
          AND flight_date < ?
          AND destination_airport_code IS NOT NULL
        ORDER BY destination_airport_code
        """,
        [origin, origin, route_start, route_end],
    ).fetchall()

    destination = destination_column.selectbox(
        "Destination",
        [None] + [row[0] for row in rows],
        format_func=lambda code: (
            "All destinations" if code is None else airport_labels.get(code, code)
        ),
        key=f"{key_prefix}_destination_{origin}",
        placeholder="All destinations",
    )

    period = period_column.selectbox("Period", PERIODS, key=f"{key_prefix}_period")
    return origin, destination, period


def main():
    """Show the app's header, then the filters and summary cards on the
    left and the destination map on the right, for the chosen origin
    and period.

    Input: none.
    Output: none. Draws the page in Streamlit.
    """
    st.set_page_config(
        page_title="Flight Reliability Check",
        layout="wide",
    )

    st.markdown("### How reliable is your flight?")
    st.caption(
        "**Flight Reliability Check** · Before you book, see how flights "
        "from five major U.S. hubs performed in 2025: how often "
        "they were canceled, how often they arrived 30+ minutes late, "
        "and which routes ran smoothly."
    )

    left_side, right_side = st.columns([1, 2])

    with left_side:
        with st.container(border=True):
            origin = st.selectbox(
                "Origin Airport",
                list(ORIGIN_CITIES),
                index=1,
                format_func=format_origin,
            )
            period = st.selectbox("Period", PERIODS, index=1)

    start_date, end_date = get_period_dates(period)

    connection = get_connection()
    airport_rows = connection.execute("""
        SELECT airport_code, city, airport_name
        FROM airports
        WHERE airport_code IS NOT NULL
        """).fetchall()

    airport_labels = {}
    for code, city, airport_name in airport_rows:
        name = ORIGIN_CITIES.get(code) or city or airport_name
        airport_labels[code] = f"{code} – {name}" if name else code
    scheduled_flights, destinations, cancellation_rate, long_delay_rate = (
        get_origin_summary(connection, origin, start_date, end_date)
    )
    destination_table = get_destination_summary(
        connection, origin, start_date, end_date
    )

    with left_side:
        flights_card, destinations_card = st.columns(2)
        flights_card.metric(
            "Scheduled Flights",
            f"{scheduled_flights:,}",
            help="All scheduled flights, including canceled ones.",
            border=True,
        )
        destinations_card.metric(
            "Destinations",
            destinations,
            help="Airports with at least one scheduled nonstop flight from this origin during the selected period.",
            border=True,
        )

        cancel_card, delay_card = st.columns(2)
        cancel_card.metric(
            "Cancellation Rate",
            format_rate(cancellation_rate),
            help="Canceled flights ÷ all scheduled flights.",
            border=True,
        )
        delay_card.metric(
            "30+ Min Delay Rate",
            format_rate(long_delay_rate),
            help=(
                "Flights arriving 30+ minutes late ÷ flights "
                "with a recorded arrival delay."
            ),
            border=True,
        )

    mapped_destinations = destination_table.dropna(subset=["long_delay_rate"])
    unmapped_count = len(destination_table) - len(mapped_destinations)

    with right_side:
        st.markdown(f"#### Where can you fly from {ORIGIN_CITIES[origin]}?")
        st.caption(
            "Bigger dots mean more scheduled flights. Greener dots show "
            "lower 30+ minute arrival delay rates, and redder dots show "
            f"higher rates, compared with {ORIGIN_CITIES[origin]}'s overall "
            "rate for the selected period. Hover over a dot for more details."
        )
        with st.container(border=True):
            st.plotly_chart(make_destination_map(mapped_destinations, long_delay_rate))
        if unmapped_count > 0:
            st.caption(
                f"{unmapped_count} destination(s) had no recorded arrivals "
                "in this period, so they aren't shown on the map."
            )

        st.caption("Data Source: Bureau of Transportation Statistics.")

    airline_tab, time_tab, timeline_tab, compare_tab = st.tabs(
        [
            "Airline Reliability",
            "Time of Day",
            "2025 Timeline & Explore a Day",
            "Compare Your Flight Options",
        ]
    )
    with time_tab:
        st.subheader("Flight Reliability by Departure Time")
        time_origin, time_destination, time_period = select_analysis_filters(
            connection, airport_labels, "time_of_day"
        )
        show_departure_window_view(
            connection,
            time_origin,
            time_destination,
            get_period_month(time_period),
        )

    with timeline_tab:
        st.subheader("Daily Flight Reliability")
        timeline_origin, timeline_destination, timeline_period = (
            select_analysis_filters(connection, airport_labels, "timeline")
        )
        timeline_start, timeline_end = get_period_dates(timeline_period)
        airline_start, airline_end = get_period_dates("All of 2025")
        airline_codes = get_route_airlines(
            connection,
            timeline_origin,
            timeline_destination,
            airline_start,
            airline_end,
        )
        timeline_airline_choice = st.selectbox(
            "Select an airline:",
            ["All airlines"] + airline_codes,
            key="timeline_airline",
            format_func=format_airline,
        )
        timeline_airline = (
            None
            if timeline_airline_choice == "All airlines"
            else timeline_airline_choice
        )

        render_timeline(
            connection,
            timeline_origin,
            timeline_start,
            timeline_end,
            destination=timeline_destination,
            airline=timeline_airline,
            airport_labels=airport_labels,
        )
        st.divider()
        render_explore_day(
            connection,
            timeline_origin,
            destination=timeline_destination,
            airline=timeline_airline,
            airport_labels=airport_labels,
        )
    with compare_tab:
        render_compare_options(
            connection,
            get_comparable_flight_summary,
            airport_labels=airport_labels,
        )
    with airline_tab:
        display_airline_reliability(connection, airport_labels)

    connection.close()


if __name__ == "__main__":
    main()
