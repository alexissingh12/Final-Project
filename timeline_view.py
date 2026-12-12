"""Display the flight timeline and Explore a Day in Streamlit."""

from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from display_labels import AIRLINE_LABELS
from timeline_queries import (
    get_day_breakdown,
    get_day_flights,
    get_day_summary,
    get_timeline,
)


def format_airline(code):
    """Take an airline code and return its code and name for display."""
    if pd.isna(code):
        return "Unknown airline"
    return AIRLINE_LABELS.get(code, code)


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
    airport_labels=None,
):
    """Take a connection and filters; render daily reliability rates.

    The start date is included; the end date is excluded.
    """

    labels = airport_labels or {}
    route = "All Five Origin Airports" if origin is None else labels.get(origin, origin)
    if destination is not None:
        route += f" → {labels.get(destination, destination)}"

    st.caption(
        f"Departures from {route} · "
        f"{start_date:%b %d, %Y} to "
        f"{end_date - timedelta(days=1):%b %d, %Y}"
    )

    metric_label = st.radio(
        "Select a reliability metric:",
        ["Cancellation Rate", "30+ Minute Arrival Delay Rate"],
        horizontal=True,
        key="timeline_metric",
    )

    metrics = {
        "Cancellation Rate": (
            "cancellation_rate",
            "cancelled_flights",
            "scheduled_flights",
        ),
        "30+ Minute Arrival Delay Rate": (
            "long_delay_rate",
            "long_delays",
            "recorded_arrivals",
        ),
    }

    rate_column, numerator_column, denominator_column = metrics[metric_label]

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

    chart_data = results.set_index("flight_date").reindex(calendar).reset_index()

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

    if rate_column == "cancellation_rate":
        count_label = " scheduled flights canceled"
    else:
        count_label = " recorded arrivals were 30+ minutes late"

    chart.update_traces(
        hovertemplate=(
            "%{x|%b %d, %Y}<br>"
            + metric_label
            + ": %{y:.1f}%<br>"
            + "%{customdata[0]:,.0f} of %{customdata[1]:,.0f}"
            + count_label
            + "<extra></extra>"
        )
    )

    chart.update_yaxes(rangemode="tozero", ticksuffix="%")
    st.plotly_chart(chart)

    if rate_column == "cancellation_rate":
        st.caption(
            "Canceled flights divided by all scheduled flights, "
            "including cancellations."
        )
    else:
        st.caption(
            "Arrivals delayed at least 30 minutes divided by flights "
            "with a recorded arrival delay."
        )

    st.caption(
        "Hover for counts. Missing rates are not plotted; " "they do not mean 0%."
    )


def render_cancellation_reasons(
    connection,
    origin,
    selected_date,
    destination=None,
    airline=None,
):
    """Take day filters and render cancellation counts by reported reason."""
    st.markdown("#### Cancellation Reasons")

    reasons = connection.execute(
        """
        SELECT
            COALESCE(
                NULLIF(TRIM(cancellation_reason), ''),
                'Reason not recorded'
            ) AS reason,
            COUNT(*) AS cancelled_flights
        FROM flights
        WHERE (? IS NULL OR origin_airport_code = ?)
          AND flight_date = CAST(? AS DATE)
          AND (? IS NULL OR destination_airport_code = ?)
          AND (? IS NULL OR marketing_airline_code = ?)
          AND was_cancelled = 1
        GROUP BY reason
        ORDER BY cancelled_flights DESC, reason;
        """,
        [
            origin,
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
            "cancelled_flights": "Canceled flights",
            "reason": "Reported reason",
        },
    )

    chart.update_yaxes(
        categoryorder="array",
        categoryarray=reasons["reason"].tolist(),
        autorange="reversed",
    )
    chart.update_xaxes(rangemode="tozero", tickformat=",d")
    if reasons["cancelled_flights"].max() <= 10:
        chart.update_xaxes(dtick=1)
    chart.update_traces(
        texttemplate="%{x:,.0f}",
        hovertemplate=("%{y}<br>" "%{x:,.0f} canceled flights" "<extra></extra>"),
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
    airport_labels=None,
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
        "Uses the origin, destination, and airline chosen above. "
        "The Period filter applies to the timeline only. "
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
        "Scheduled Flights",
        f"{int(summary['scheduled_flights']):,}",
    )

    columns[1].metric(
        "Cancellation Rate",
        format_rate(summary["cancellation_rate"]),
    )
    columns[1].caption(
        f"{int(summary['cancelled_flights']):,} canceled out of "
        f"{int(summary['scheduled_flights']):,} scheduled flights."
    )

    columns[2].metric(
        "30+ Minute Arrival Delay Rate",
        format_rate(summary["long_delay_rate"]),
    )
    long_delays = int(summary["long_delays"])
    verb = "was" if long_delays == 1 else "were"
    columns[2].caption(
        f"{long_delays:,} of {int(summary['recorded_arrivals']):,} "
        f"recorded arrivals {verb} at least 30 minutes late."
    )

    st.markdown("#### Day Breakdown")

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
    elif group_options[group_label] == "destination" and airport_labels:
        breakdown["category"] = breakdown["category"].replace(airport_labels)
    elif group_options[group_label] == "departure_window":
        breakdown["category"] = breakdown["category"].replace(
            {
                "Before 6 a.m.": "Overnight (before 6 a.m.)",
                "6 a.m.–noon": "Morning (6 a.m.–noon)",
                "Noon–6 p.m.": "Afternoon (noon–6 p.m.)",
                "6 p.m. onward": "Evening (6 p.m. onward)",
            }
        )

    breakdown = breakdown.rename(
        columns={
            "category": group_label,
            "scheduled_flights": "Scheduled Flights",
            "cancelled_flights": "Canceled Flights",
            "cancellation_rate": "Cancellation Rate",
            "recorded_arrivals": "Recorded Arrivals",
            "long_delays": "30+ Minute Delays",
            "long_delay_rate": "30+ Minute Arrival Delay Rate",
        }
    )

    st.dataframe(
        breakdown.style.format(
            {
                "Scheduled Flights": "{:,}",
                "Canceled Flights": "{:,}",
                "Recorded Arrivals": "{:,}",
                "30+ Minute Delays": "{:,}",
                "Cancellation Rate": "{:.1f}%",
                "30+ Minute Arrival Delay Rate": "{:.1f}%",
            },
            na_rep="No data",
        ),
        hide_index=True,
    )

    render_cancellation_reasons(
        connection,
        origin,
        selected_date,
        destination=destination,
        airline=airline,
    )

    st.markdown("#### Individual Flights")

    flights = get_day_flights(connection, **filters)
    departure_times = flights["scheduled_departure_local"].replace("24:00", "00:00")
    flights["scheduled_departure_local"] = (
        pd.to_datetime(departure_times, format="%H:%M", errors="coerce")
        .dt.strftime("%I:%M %p")
        .str.lstrip("0")
        .fillna("—")
    )
    flights["airline"] = flights["airline"].map(format_airline)
    flights["outcome"] = flights["outcome"].replace(
        {
            "Cancelled": "Canceled",
            "By scheduled arrival time": "On time or early",
        }
    )

    if airport_labels:
        flights["destination"] = flights["destination"].replace(airport_labels)

    flight_list = flights[
        [
            "airline",
            "flight_number",
            "origin",
            "destination",
            "scheduled_departure_local",
            "outcome",
            "cancellation_reason",
        ]
    ].rename(
        columns={
            "airline": "Airline",
            "flight_number": "Flight Number",
            "origin": "Origin",
            "destination": "Destination",
            "scheduled_departure_local": "Scheduled Departure",
            "outcome": "Outcome",
            "cancellation_reason": "Cancellation Reason",
        }
    )

    st.caption(
        f"{len(flight_list):,} flights, initially sorted by "
        "scheduled departure time."
    )
    st.dataframe(flight_list, hide_index=True)
