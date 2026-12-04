from calendar import month_name

import altair as alt
import streamlit as st

from airline_reliability import airline_reliability
from database import get_connection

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


def display_airline_reliability(connection):
    """Show airline reliability filters, a rate chart, and a table.
    Input: DuckDB connection
    Output: displays in Streamlit
    """
    st.subheader("Airline reliability")

    origins = connection.execute(
        """
        SELECT DISTINCT origin_airport_code
        FROM flights
        ORDER BY origin_airport_code
        """
    ).fetchall()

    origin = st.selectbox(
        "Origin",
        [None] + [row[0] for row in origins],
        format_func=lambda code: code or "All origins",
        key="airline_reliability_origin",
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

    destination = st.selectbox(
        "Destination",
        [None] + [row[0] for row in destinations],
        format_func=lambda code: code or "All destinations",
        key=f"airline_reliability_destination_{origin}",
    )

    month = st.selectbox(
        "Month",
        [None] + list(range(1, 13)),
        format_func=lambda number: month_name[number] if number else "Full year",
        key="airline_reliability_month",
    )

    rate_columns = {
        "Cancellation rate": "cancellation_rate",
        "30+ minute arrival delay rate": "late_30_plus_rate",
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
        "Airlines serve different mixes of routes and times, so this "
        "table describes performance across the 2025 flights in our "
        "data. Use a specific route to compare options for a trip."
    )

    results = airline_reliability(
        connection, origin=origin, destination=destination, month=month
    )

    if results.empty:
        st.info("No flights match these filters.")
        return

    results["airline"] = results["airline"].replace(AIRLINE_NAMES)
    results = results.sort_values(
        rate_column, ascending=False, na_position="last"
    )
    chart_data = results.dropna(subset=[rate_column])

    if chart_data.empty:
        st.info("No data for the selected rate.")
    else:
        denominator = (
            "scheduled_flights"
            if rate_column == "cancellation_rate"
            else "punctuality_arrivals"
        )
        chart = alt.Chart(chart_data).encode(
            y=alt.Y("airline:N", sort=chart_data["airline"].tolist(), title="Airline"),
            x=alt.X(
                f"{rate_column}:Q",
                title=metric,
                axis=alt.Axis(format=".0%"),
                scale=alt.Scale(
                    domain=[0, max(0.05, chart_data[rate_column].max() * 1.2)]
                ),
            ),
        )
        bars = chart.mark_bar().encode(
            tooltip=[
                alt.Tooltip("airline:N", title="Airline"),
                alt.Tooltip(f"{rate_column}:Q", title=metric, format=".1%"),
                alt.Tooltip(f"{denominator}:Q", title="Flights used", format=","),
            ]
        )
        labels = chart.mark_text(align="left", dx=5).encode(
            text=alt.Text(f"{rate_column}:Q", format=".1%")
        )
        st.altair_chart(bars + labels)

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
            "scheduled_flights": "Scheduled flights",
            "cancellations": "Cancellations",
            "cancellation_rate": "Cancellation rate",
            "punctuality_arrivals": "Recorded arrivals",
            "on_time_rate": "On time or early",
            "late_under_30_rate": "Late by under 30 min",
            "late_30_plus_rate": "Late by 30+ min",
        }
    )

    st.dataframe(
        table.style.format(
            {
                "Scheduled flights": "{:,}",
                "Cancellations": "{:,}",
                "Cancellation rate": "{:.1%}",
                "Recorded arrivals": "{:,}",
                "On time or early": "{:.1%}",
                "Late by under 30 min": "{:.1%}",
                "Late by 30+ min": "{:.1%}",
            },
            na_rep="No data",
        ),
        hide_index=True,
    )


if __name__ == "__main__":
    with get_connection() as connection:
        display_airline_reliability(connection)
