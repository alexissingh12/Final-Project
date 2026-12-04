import streamlit as st
import plotly.express as px

from database import get_connection
from departure_windows import departure_window_reliability


def show_departure_window_view(
    connection, origin=None, destination=None, month=None, airline=None
):
    """Display flight reliability by scheduled departure window.

    Input:
        connection: an open DuckDB connection.
        origin: origin airport code, or None for all origins.
        destination: destination airport code, or None for all destinations.
        month: month number (1-12), or None for all months.
        airline: marketing airline code, or None for all airlines.

    Output:
        None. Displays an interactive bar chart and a table
        of flight reliability statistics in Streamlit.
    """

    results = departure_window_reliability(
        connection, origin, destination, month, airline
    )

    if results.empty:
        st.info("No scheduled flights match the selected filters.")
        return

    window_order = ["Overnight", "Morning", "Afternoon", "Evening"]

    results = results.set_index("departure_window")
    results = results.reindex(window_order)
    results = results.reset_index()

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
        ["Cancellation Rate", "Long-Delay Rate"],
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
        category_orders={"departure_window": window_order},
        labels={
            "departure_window": "Scheduled Departure Window",
            rate_column: metric + " (%)",
        },
    )

    st.plotly_chart(fig)

    st.subheader("Underlying Flight Statistics")

    if metric == "Cancellation Rate":
        st.dataframe(
            results[
                [
                    "departure_window",
                    "scheduled_flights",
                    "cancelled_flights",
                    "cancellation_rate",
                ]
            ],
            column_config={
                "cancellation_rate": st.column_config.NumberColumn(
                    "Cancellation Rate", format="%.1f%%"
                )
            },
        )
    else:
        st.dataframe(
            results[
                [
                    "departure_window",
                    "scheduled_flights",
                    "recorded_arrivals",
                    "long_delays",
                    "long_delay_rate",
                ]
            ],
            column_config={
                "long_delay_rate": st.column_config.NumberColumn(
                    "Long-Delay Rate", format="%.1f%%"
                )
            },
        )


def main():
    """Test the departure-window visualization."""

    connection = get_connection()

    origin = st.selectbox(
        "Select an origin airport:", ["All Origins", "ATL", "DFW", "JFK", "LAX", "ORD"]
    )

    if origin == "All Origins":
        origin = None

    destinations = connection.execute(
        """
		SELECT DISTINCT destination_airport_code
		FROM flights
		WHERE (? IS NULL OR origin_airport_code = ?)
		ORDER BY destination_airport_code
		""",
        [origin, origin],
    ).df()

    destination = st.selectbox(
        "Select a destination airport:",
        ["All Destinations"] + destinations["destination_airport_code"].tolist(),
    )

    if destination == "All Destinations":
        destination = None

    month = st.selectbox(
        "Select a month:", ["All Months", 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    )

    if month == "All Months":
        month = None

    airlines = connection.execute(
        """
		SELECT DISTINCT marketing_airline_code
		FROM flights
		WHERE (? IS NULL OR origin_airport_code = ?)
			AND (? IS NULL OR destination_airport_code = ?)
			AND (? IS NULL OR MONTH (flight_date) = ?)
		ORDER BY marketing_airline_code
		""",
        [origin, origin, destination, destination, month, month],
    ).df()

    airline = st.selectbox(
        "Select an airline:",
        ["All Airlines"] + airlines["marketing_airline_code"].tolist(),
    )

    if airline == "All Airlines":
        airline = None

    show_departure_window_view(connection, origin, destination, month, airline)

    connection.close()


if __name__ == "__main__":
    main()
