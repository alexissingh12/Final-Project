"""Display the flight timeline and Explore a Day in Streamlit."""

from calendar import month_name
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from database import get_connection
from timeline_queries import (
    get_day_breakdown,
    get_day_flights,
    get_day_summary,
    get_timeline,
)

AIRLINE_NAMES = {
    "AA": "American Airlines",
    "DL": "Delta Air Lines",
    "UA": "United Airlines",
    "WN": "Southwest Airlines",
    "B6": "JetBlue",
    "F9": "Frontier Airlines",
    "AS": "Alaska Airlines",
    "NK": "Spirit Airlines",
    "HA": "Hawaiian Airlines",
    "G4": "Allegiant Air",
}


def format_airline(code):
    """Take an airline code and return its code and name for display."""
    if pd.isna(code):
        return "Unknown airline"
    name = AIRLINE_NAMES.get(code)
    return f"{code}- {name}" if name else code

def format_rate(value):
    """Take a percentage value and return a label or 'No data'."""
    if pd.isna(value):
        return "No data"
    return f"{value:.1f}%"


def render_timeline(
    connection,
    origin,
    start_date,
    end_date,
    destination=None,
    airline=None,
):
    """Take a connection and filters; render daily reliability rates.

    The start date is included; the end date is excluded.
    """
    st.subheader("Daily flight reliability")

    st.caption(
        f"Departures from {origin}: "
        f"{start_date:%b %d, %Y} to "
        f"{end_date - timedelta(days=1):%b %d, %Y}. "
        "Historical results describe past performance."
    )

    metric_label = st.radio(
        "Show",
        ["Cancellation rate", "30+ minute arrival-delay rate"],
        horizontal=True,
        key="timeline_metric",
    )

    metrics = {
        "Cancellation rate": (
            "cancellation_rate",
            "cancelled_flights",
            "scheduled_flights",
        ),
        "30+ minute arrival-delay rate": (
            "long_delay_rate",
            "long_delays",
            "recorded_arrivals",
        ),
    }

    rate_column, numerator_column, denominator_column = metrics[
        metric_label
    ]

    results = get_timeline(
        connection,
        origin=origin,
        start_date=start_date,
        end_date=end_date,
        destination=destination,
        airline=airline,
    )

    if results.empty:
        st.info("No matching flights for this selection.")
        return

    if results[denominator_column].sum() == 0:
        st.info("No data: no eligible flights for this rate.")
        return

    results["flight_date"] = pd.to_datetime(results["flight_date"])

    # Missing dates remain missing rather than becoming zero-rate days.
    calendar = pd.date_range(
        start_date,
        end_date - timedelta(days=1),
        name="flight_date",
    )

    chart_data = (
        results.set_index("flight_date")
        .reindex(calendar)
        .reset_index()
    )

    chart_options = {
        "data_frame": chart_data,
        "x": "flight_date",
        "y": rate_column,
        "custom_data": [numerator_column, denominator_column],
        "labels": {
            "flight_date": "Date",
            rate_column: f"{metric_label} (%)",
        },
    }

    if (end_date - start_date).days <= 31:
        chart = px.bar(**chart_options)
    else:
        chart = px.scatter(**chart_options)
        chart.update_traces(marker={"size": 6})

    chart.update_traces(
        hovertemplate=(
            "%{x|%b %d, %Y}<br>"
            "Rate: %{y:.1f}%<br>"
            "Count: %{customdata[0]:,.0f}"
            " of %{customdata[1]:,.0f}"
            "<extra></extra>"
        )
    )

    chart.update_yaxes(rangemode="tozero")
    st.plotly_chart(chart)

    if rate_column == "cancellation_rate":
        st.caption(
            "Cancelled flights divided by all scheduled flights, "
            "including cancellations."
        )
    else:
        st.caption(
            "Arrivals delayed at least 30 minutes divided by flights "
            "with a recorded arrival delay."
        )

    st.caption(
        "Hover for counts. Missing rates are not plotted; "
        "they do not mean 0%."
    )


def render_cancellation_reasons(
    connection,
    origin,
    selected_date,
    destination=None,
    airline=None,
):
    """Take day filters and render cancellation counts by reported reason."""
    st.markdown("#### Cancellation reasons")

    reasons = connection.execute(
        """
        SELECT
            COALESCE(
                NULLIF(TRIM(cancellation_reason), ''),
                'Reason not recorded'
            ) AS reason,
            COUNT(*) AS cancelled_flights
        FROM flights
        WHERE origin_airport_code = ?
          AND flight_date = CAST(? AS DATE)
          AND (? IS NULL OR destination_airport_code = ?)
          AND (? IS NULL OR marketing_airline_code = ?)
          AND was_cancelled = 1
        GROUP BY reason
        ORDER BY cancelled_flights DESC, reason;
        """,
        [
            origin,
            selected_date,
            destination,
            destination,
            airline,
            airline,
        ],
    ).df()

    if reasons.empty:
        st.info("No cancellations in this selection.")
        return

    chart = px.bar(
        reasons,
        x="cancelled_flights",
        y="reason",
        orientation="h",
        text="cancelled_flights",
        labels={
            "cancelled_flights": "Cancelled flights",
            "reason": "Reported reason",
        },
    )

    chart.update_yaxes(
        categoryorder="array",
        categoryarray=reasons["reason"].tolist(),
        autorange="reversed",
    )
    chart.update_xaxes(rangemode="tozero", tickformat=",d")
    chart.update_traces(
        hovertemplate=(
            "%{y}<br>"
            "%{x:,.0f} cancelled flights"
            "<extra></extra>"
        )
    )

    st.plotly_chart(chart)
    st.caption(
        "Reported cancellation reasons only. "
        "Reasons for arrival delays are not available in this dataset."
    )


def render_explore_day(
    connection,
    origin,
    destination=None,
    airline=None,
):
    """Take a connection and filters; show a selected day's flight results."""
    st.subheader("Explore a Day")

    selected_date = st.date_input(
        "Choose a date in 2025",
        value=date(2025, 1, 10),
        min_value=date(2025, 1, 1),
        max_value=date(2025, 12, 31),
        key="explore_day_date",
    )

    st.caption(
        "Uses the origin and destination chosen above. "
        "This date is independent of the timeline period. "
        "Departure times are local to the origin airport."
    )

    filters = {
        "origin": origin,
        "flight_date": selected_date,
        "destination": destination,
        "airline": airline,
    }

    summary = get_day_summary(connection, **filters).iloc[0]

    if summary["scheduled_flights"] == 0:
        st.info("No matching flights for this date and selection.")
        return

    columns = st.columns(3)

    columns[0].metric(
        "Scheduled flights",
        f"{int(summary['scheduled_flights']):,}",
    )

    columns[1].metric(
        "Cancellation rate",
        format_rate(summary["cancellation_rate"]),
    )
    columns[1].caption(
        f"{int(summary['cancelled_flights']):,} cancelled out of "
        f"{int(summary['scheduled_flights']):,} scheduled flights."
    )

    columns[2].metric(
        "30+ minute arrival-delay rate",
        format_rate(summary["long_delay_rate"]),
    )
    columns[2].caption(
        f"{int(summary['long_delays']):,} long delays out of "
        f"{int(summary['recorded_arrivals']):,} recorded arrivals."
    )

    st.markdown("#### Day breakdown")

    group_options = {
        "Airline": "airline",
        "Destination": "destination",
        "Departure window": "departure_window",
    }

    group_label = st.selectbox(
        "Group flights by",
        list(group_options),
        key="explore_day_group",
    )

    breakdown = get_day_breakdown(
        connection,
        group_by=group_options[group_label],
        **filters,
    )

    if group_options[group_label] == "airline":
        breakdown["category"] = breakdown["category"].map(format_airline)

    for column in ["cancellation_rate", "long_delay_rate"]:
        breakdown[column] = breakdown[column].map(format_rate)

    breakdown = breakdown.rename(
        columns={
            "category": group_label,
            "scheduled_flights": "Scheduled flights",
            "cancelled_flights": "Cancelled flights",
            "cancellation_rate": "Cancellation rate",
            "recorded_arrivals": "Recorded arrivals",
            "long_delays": "30+ minute delays",
            "long_delay_rate": "30+ minute delay rate",
        }
    )

    st.dataframe(breakdown, hide_index=True)

    render_cancellation_reasons(
        connection,
        origin,
        selected_date,
        destination=destination,
        airline=airline,
    )

    st.markdown("#### Individual flights")

    flights = get_day_flights(connection, **filters)
    flights["airline"] = flights["airline"].map(format_airline)

    flight_list = flights[
        [
            "airline",
            "flight_number",
            "destination",
            "scheduled_departure_local",
            "outcome",
            "cancellation_reason",
        ]
    ].rename(
        columns={
            "airline": "Airline",
            "flight_number": "Flight number",
            "destination": "Destination",
            "scheduled_departure_local": "Scheduled departure",
            "outcome": "Outcome",
            "cancellation_reason": "Cancellation reason",
        }
    )

    st.caption(
        f"{len(flight_list):,} flights, initially sorted by "
        "scheduled departure time."
    )
    st.dataframe(flight_list, hide_index=True)


def main():
    """Open the shared database and display both views with local filters."""
    st.set_page_config(page_title="Flight Reliability", layout="wide")
    st.title("2025 Flight Reliability")

    with get_connection() as connection:
        origins = [
            row[0]
            for row in connection.execute(
                """
                SELECT DISTINCT origin_airport_code
                FROM flights
                ORDER BY origin_airport_code;
                """
            ).fetchall()
        ]

        if not origins:
            st.info("No flight data is available.")
            return

        origin = st.sidebar.selectbox(
            "Origin",
            origins,
            index=origins.index("DFW") if "DFW" in origins else 0,
            key="timeline_origin",
        )

        destinations = [
            row[0]
            for row in connection.execute(
                """
                SELECT DISTINCT destination_airport_code
                FROM flights
                WHERE origin_airport_code = ?
                  AND destination_airport_code IS NOT NULL
                ORDER BY destination_airport_code;
                """,
                [origin],
            ).fetchall()
        ]

        destination = st.sidebar.selectbox(
            "Destination",
            [None] + destinations,
            format_func=lambda value: value or "All destinations",
            key=f"timeline_destination_{origin}",
        )

        airlines = [
            row[0]
            for row in connection.execute(
                """
                SELECT DISTINCT marketing_airline_code
                FROM flights
                WHERE origin_airport_code = ?
                  AND marketing_airline_code IS NOT NULL
                ORDER BY marketing_airline_code;
                """,
                [origin],
            ).fetchall()
        ]

        airline = st.sidebar.selectbox(
            "Marketing airline",
            [None] + airlines,
            format_func=lambda value: (
                "All airlines" if value is None else format_airline(value)
            ),
            key=f"timeline_airline_{origin}",
        )

        month = st.sidebar.selectbox(
            "Timeline period",
            list(range(13)),
            index=1,
            format_func=lambda value: (
                "All of 2025" if value == 0 else month_name[value]
            ),
            key="timeline_period",
        )

        if month == 0:
            start_date = date(2025, 1, 1)
            end_date = date(2026, 1, 1)
        else:
            start_date = date(2025, month, 1)
            end_date = (
                date(2026, 1, 1)
                if month == 12
                else date(2025, month + 1, 1)
            )

        render_timeline(
            connection,
            origin,
            start_date,
            end_date,
            destination=destination,
            airline=airline,
        )

        render_explore_day(
            connection,
            origin,
            destination=destination,
            airline=airline,
        )


if __name__ == "__main__":
    main()