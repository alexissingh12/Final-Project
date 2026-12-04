import streamlit as st
import plotly.express as px

from departure_windows import departure_window_reliability
from display_labels import AIRLINE_LABELS


def show_departure_window_view(
    connection,
    origin=None,
    destination=None,
    month=None,
):
    """Display flight reliability by scheduled departure window.

    Input:
        connection: an open DuckDB connection.
        origin: origin airport code, or None for all origins.
        destination: destination airport code, or None for all destinations.
        month: month number (1-12), or None for all months.

    Output:
        None. Displays an interactive bar chart and a table
        of flight reliability statistics in Streamlit.
    """
    airlines = connection.execute(
        """
        SELECT DISTINCT marketing_airline_code
        FROM flights
        WHERE (? IS NULL OR origin_airport_code = ?)
            AND (? IS NULL OR destination_airport_code = ?)
            AND (? IS NULL OR MONTH(flight_date) = ?)
        ORDER BY marketing_airline_code
        """,
        [origin, origin, destination, destination, month, month],
    ).df()

    airline = st.selectbox(
        "Select an airline:",
        ["All Airlines"] + airlines["marketing_airline_code"].tolist(),
        format_func=lambda code: AIRLINE_LABELS.get(code, code),
    )

    if airline == "All Airlines":
        airline = None

    results = departure_window_reliability(
        connection, origin, destination, month, airline
    )

    if results.empty:
        st.info("No scheduled flights match the selected filters.")
        return

    window_labels = {
        "Overnight": "Overnight (before 6 a.m.)",
        "Morning": "Morning (6 a.m.–noon)",
        "Afternoon": "Afternoon (noon–6 p.m.)",
        "Evening": "Evening (6 p.m. onward)",
    }

    results = results.set_index("departure_window")
    results = results.reindex(list(window_labels))
    results = results.rename(index=window_labels).reset_index()
    window_order = list(window_labels.values())

    count_columns = [
        "scheduled_flights",
        "cancelled_flights",
        "recorded_arrivals",
        "long_delays",
    ]

    results[count_columns] = results[count_columns].fillna(0).astype(int)

    st.subheader("Flight Reliability by Departure Time")

    metric = st.radio(
        "Select a reliability metric:",
        ["Cancellation Rate", "30+ Minute Arrival Delay Rate"],
        horizontal=True,
    )

    if metric == "Cancellation Rate":
        rate_column = "cancellation_rate"
        st.caption("Percentage of all scheduled flights that were cancelled.")
    else:
        rate_column = "long_delay_rate"
        st.caption(
            "Percentage of flights with recorded arrival delays "
            "that arrived at least 30 minutes late."
        )

    st.caption(
        "Missing rates indicate insufficient data to calculate "
        "the selected metric, not a 0% rate."
    )

    fig = px.bar(
        results,
        x="departure_window",
        y=rate_column,
        text=rate_column,
        category_orders={"departure_window": window_order},
        labels={
            "departure_window": "Scheduled Departure Window",
            rate_column: metric + " (%)",
        },
    )

    fig.update_yaxes(tickformat=".1f", ticksuffix="%")
    fig.update_traces(
        texttemplate="%{y:.1f}%",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{x}<br>" + metric + ": %{y:.1f}%<extra></extra>",
    )

    st.plotly_chart(fig)
    table_results = results.copy()
    for column in ["cancellation_rate", "long_delay_rate"]:
        table_results[column] = (
            table_results[column]
            .map("{:.1f}%".format, na_action="ignore")
            .fillna("No data")
        )
    st.subheader("Underlying Flight Statistics")

    if metric == "Cancellation Rate":
        st.dataframe(
            table_results[
                [
                    "departure_window",
                    "scheduled_flights",
                    "cancelled_flights",
                    "cancellation_rate",
                ]
            ].style.format("{:,}", subset=["scheduled_flights", "cancelled_flights"]),
            hide_index=True,
            column_config={
                "departure_window": "Scheduled Departure Window",
                "scheduled_flights": "Scheduled Flights",
                "cancelled_flights": "Cancelled Flights",
                "cancellation_rate": "Cancellation Rate",
            },
        )
    else:
        st.dataframe(
            table_results[
                [
                    "departure_window",
                    "scheduled_flights",
                    "recorded_arrivals",
                    "long_delays",
                    "long_delay_rate",
                ]
            ].style.format(
                "{:,}", subset=["scheduled_flights", "recorded_arrivals", "long_delays"]
            ),
            hide_index=True,
            column_config={
                "departure_window": "Scheduled Departure Window",
                "scheduled_flights": "Scheduled Flights",
                "recorded_arrivals": "Recorded Arrivals",
                "long_delays": "30+ Minute Delays",
                "long_delay_rate": "30+ Minute Arrival Delay Rate",
            },
        )
