from datetime import date, time
from display_labels import AIRLINE_LABELS

import streamlit as st


def airline_label(airline_code):
    """Return an airline name and code for display.

    Input: a marketing airline code.
    Output: the full airline name followed by its code.
    """
    return AIRLINE_LABELS.get(airline_code, airline_code)


def departure_window(selected_time):
    """Return the shared departure-window name for a selected time.

    Input: a datetime.time value.
    Output: Overnight, Morning, Afternoon, or Evening.
    """
    if selected_time.hour < 6:
        return "Overnight (before 6 a.m.)"
    if selected_time.hour < 12:
        return "Morning (6 a.m.–noon)"
    if selected_time.hour < 18:
        return "Afternoon (noon–6 p.m.)"
    return "Evening (6 p.m. onward)"


def render_compare_options(
    connection, get_summary, origin, destination, airport_labels=None
):
    """Show the form and results for comparing proposed flight options.

    Input: a DuckDB connection, a summary function, and the selected
    origin and destination airport codes.
    Output: renders the comparison form and results in Streamlit.
    """
    st.subheader("Compare Your Flight Options")

    if destination is None:
        st.info("Choose your destination above to compare options.")
        return

    labels = airport_labels or {}
    origin_label = labels.get(origin, origin)
    destination_label = labels.get(destination, destination)

    st.write(
        f"Compare historical performance for {origin_label} → {destination_label}. "
        "Each option uses 2025 flights from the same route and airline in the same month and departure window as the provided flight."
    )

    airline_codes = [
        row[0]
        for row in connection.execute(
            """
            SELECT DISTINCT marketing_airline_code
            FROM flights
            WHERE origin_airport_code = ?
                AND destination_airport_code = ?
            ORDER BY marketing_airline_code
            """,
            [origin, destination],
        ).fetchall()
    ]

    if not airline_codes:
        st.info("No airlines have scheduled flights on this route in our data.")
        return

    option_count = st.selectbox(
        "Number of flight options you'd like to compare:", [1, 2, 3]
    )
    today = date.today()
    with st.form("compare_options_form"):
        st.caption(
            "For your flight option(s), select the airline, scheduled date, "
            "and scheduled departure time."
        )
        options = []

        for index in range(option_count):
            st.markdown(f"#### Option {index + 1}")

            airline_code = st.selectbox(
                "Select an airline:",
                airline_codes,
                format_func=airline_label,
                key=f"airline_{index}",
            )
            proposed_date = st.date_input(
                "Scheduled date:",
                value=today,
                min_value=today,
                key=f"date_{index}",
            )
            departure_time_input = st.time_input(
                "Scheduled departure time:",
                value=time(15, 0),
                key=f"time_{index}",
                format="12h",
            )

            options.append(
                {
                    "airline_code": airline_code,
                    "proposed_date": proposed_date,
                    "departure_time": departure_time_input,
                }
            )

        submitted = st.form_submit_button("Compare options")

    if not submitted:
        return

    st.caption(
        "Results use 2025 flights on the same route and airline. "
        "The chosen date determines the month, and the chosen "
        "departure time determines the departure window."
    )

    result_columns = st.columns(option_count)

    for index, (column, option) in enumerate(
        zip(result_columns, options),
        start=1,
    ):
        departure_time_input = option["departure_time"]
        departure_time_hhmm = (
            departure_time_input.hour * 100 + departure_time_input.minute
        )

        result = get_summary(
            connection,
            origin,
            destination,
            option["airline_code"],
            option["proposed_date"],
            departure_time_hhmm,
        )

        with column:
            st.markdown(f"#### Option {index}: {airline_label(option['airline_code'])}")
            st.caption(
                f"{option['proposed_date'].strftime('%B')} · "
                f"{departure_window(departure_time_input)}"
            )

            if result["scheduled_flights"] == 0:
                st.info("No comparable flights in our data.")
                continue

            cancellation_rate = result["cancellation_rate"]
            if cancellation_rate is None:
                cancellation_display = "No data"
            else:
                cancellation_display = f"{cancellation_rate:.1%}"

            delay_rate = result["long_delay_rate"]
            if delay_rate is None:
                delay_display = "No data"
            else:
                delay_display = f"{delay_rate:.1%}"

            st.metric("Cancellation Rate", cancellation_display)
            st.caption(
                f"{result['cancellations']} of "
                f"{result['scheduled_flights']} scheduled flights canceled."
            )
            st.metric("30+ Minute Arrival Delay Rate", delay_display)
            st.caption(
                f"{result['long_delays']} of "
                f"{result['recorded_arrivals']} recorded arrivals "
                "were delayed 30+ minutes."
            )
