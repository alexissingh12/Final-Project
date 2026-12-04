import streamlit as st

from airline_reliability import airline_reliability
from database import get_connection


def render_airline_reliability(connection):
    """Take DuckDB connection and display the airline reliability."""
    st.subheader("Airline reliability")
    st.caption("2025 flights departing from ATL, DFW, JFK, LAX, and ORD.")

    results = airline_reliability(connection)
    table = results[
        [
            "airline",
            "scheduled_flights",
            "cancellation_rate",
            "on_time_rate",
            "late_under_30_rate",
            "late_30_plus_rate",
        ]
    ].rename(
        columns={
            "airline": "Airline",
            "scheduled_flights": "Scheduled flights",
            "cancellation_rate": "Cancellation rate",
            "on_time_rate": "On time or early",
            "late_under_30_rate": "Late by under 30 min",
            "late_30_plus_rate": "Late by 30+ min",
        }
    )

    st.dataframe(
        table.style.format(
            {
                "Scheduled flights": "{:,}",
                "Cancellation rate": "{:.1%}",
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
        render_airline_reliability(connection)
