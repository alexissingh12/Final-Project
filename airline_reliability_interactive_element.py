from calendar import month_name

import plotly.express as px
import streamlit as st

from airline_reliability import airline_reliability
from display_labels import AIRLINE_LABELS


def display_airline_reliability(connection, airport_labels):
    """Show airline reliability filters, a rate chart, and a table.
    Input: DuckDB connection
    Output: displays in Streamlit
    """
    st.subheader("Airline Reliability")

    origin_column, destination_column, period_column = st.columns(3)

    origins = connection.execute("""
        SELECT DISTINCT origin_airport_code
        FROM flights
        ORDER BY origin_airport_code
        """).fetchall()

    origin = origin_column.selectbox(
        "Origin",
        [None] + [row[0] for row in origins],
        format_func=lambda code: (
            airport_labels.get(code, code) if code else "All five origin airports"
        ),
        key="airline_reliability_origin",
        placeholder="All five origin airports",
    )

    destinations = connection.execute(
        """
        SELECT DISTINCT destination_airport_code
        FROM flights
        WHERE (? IS NULL OR origin_airport_code = ?)
        ORDER BY destination_airport_code
        """,
        [origin, origin],
    ).fetchall()

    destination = destination_column.selectbox(
        "Destination",
        [None] + [row[0] for row in destinations],
        format_func=lambda code: (
            airport_labels.get(code, code) if code else "All destinations"
        ),
        key=f"airline_reliability_destination_{origin}",
        placeholder="All destinations",
    )

    month = period_column.selectbox(
        "Period",
        [None] + list(range(1, 13)),
        format_func=lambda number: (
            month_name[number] if number is not None else "All of 2025"
        ),
        key="airline_reliability_month",
        placeholder="All of 2025",
    )

    rate_columns = {
        "Cancellation Rate": "cancellation_rate",
        "30+ Minute Arrival Delay Rate": "late_30_plus_rate",
    }
    metric = st.selectbox(
        "Compare by", list(rate_columns), key="airline_reliability_metric"
    )
    rate_column = rate_columns[metric]

    if origin is None:
        st.caption("Flights from ATL, DFW, JFK, LAX, and ORD")
    else:
        st.caption(f"Flights from {origin}")
    st.caption(
        "Airlines serve different mixes of routes and departure times. "
        "The chart and table summarize flights matching your filters. "
        "Use a specific route to compare options for a trip."
    )

    results = airline_reliability(
        connection, origin=origin, destination=destination, month=month
    )

    if results.empty:
        st.info("No flights match these filters.")
        return

    results["airline"] = results["airline"].replace(AIRLINE_LABELS)
    results = results.sort_values(rate_column, ascending=False, na_position="last")
    chart_data = results.dropna(subset=[rate_column])

    if chart_data.empty:
        st.info("No data for the selected rate.")
    else:
        denominator = (
            "scheduled_flights"
            if rate_column == "cancellation_rate"
            else "punctuality_arrivals"
        )
        denominator_label = (
            "Scheduled Flights"
            if denominator == "scheduled_flights"
            else "Recorded Arrivals"
        )
        chart = px.bar(
            chart_data,
            x=rate_column,
            y="airline",
            orientation="h",
            text=rate_column,
            labels={rate_column: metric, "airline": "Airline"},
            custom_data=[denominator],
        )
        chart.update_yaxes(
            categoryorder="array",
            categoryarray=chart_data["airline"].tolist(),
            autorange="reversed",
        )
        chart.update_xaxes(tickformat=".1%", rangemode="tozero")
        chart.update_traces(
            texttemplate="%{x:.1%}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "%{y}<br>"
                + metric
                + ": %{x:.1%}<br>"
                + denominator_label
                + ": %{customdata[0]:,d}<extra></extra>"
            ),
        )
        st.plotly_chart(chart)

    table = results[
        [
            "airline",
            "scheduled_flights",
            "cancellations",
            "cancellation_rate",
            "punctuality_arrivals",
            "on_time_rate",
            "late_under_30_rate",
            "late_30_plus_rate",
        ]
    ].rename(
        columns={
            "airline": "Airline",
            "scheduled_flights": "Scheduled Flights",
            "cancellations": "Cancellations",
            "cancellation_rate": "Cancellation Rate",
            "punctuality_arrivals": "Recorded Arrivals",
            "on_time_rate": "On Time or Early",
            "late_under_30_rate": "Late by Under 30 Min",
            "late_30_plus_rate": "Late by 30+ Min",
        }
    )

    st.dataframe(
        table.style.format(
            {
                "Scheduled Flights": "{:,}",
                "Cancellations": "{:,}",
                "Cancellation Rate": "{:.1%}",
                "Recorded Arrivals": "{:,}",
                "On Time or Early": "{:.1%}",
                "Late by Under 30 Min": "{:.1%}",
                "Late by 30+ Min": "{:.1%}",
            },
            na_rep="No data",
        ),
        hide_index=True,
    )
