from datetime import date, time

import streamlit as st


def departure_window(selected_time):
    """Return the shared departure window for a selected local time."""
    if selected_time.hour < 6:
        return "before 6 a.m."
    if selected_time.hour < 12:
        return "6 a.m. to before noon"
    if selected_time.hour < 18:
        return "noon to before 6 p.m."
    return "6 p.m. onward"


def render_compare_options(connection, get_summary):
    """Show a form for comparing one to three proposed flight options.

    Inputs: a DuckDB connection and the Issue A summary function.
    Output: renders the comparison form and results in Streamlit.
    """
    st.subheader("Compare flight options")
    st.write(
        "Compare historical performance for flights on the same route. "
        "Results use comparable flights from 2025."
    )

    origin_codes = [
        row[0]
        for row in connection.execute(
            """
            SELECT DISTINCT origin_airport_code
            FROM flights
            ORDER BY origin_airport_code
            """
        ).fetchall()
    ]

    airline_codes = [
        row[0]
        for row in connection.execute(
            """
            SELECT DISTINCT marketing_airline_code
            FROM flights
            ORDER BY marketing_airline_code
            """
        ).fetchall()
    ]

    if not origin_codes or not airline_codes:
        st.info("No flight data is available.")
        return

    origin_code = st.selectbox("Origin", origin_codes)

    destination_codes = [
        row[0]
        for row in connection.execute(
            """
            SELECT DISTINCT destination_airport_code
            FROM flights
            WHERE origin_airport_code = ?
            ORDER BY destination_airport_code
            """,
            [origin_code],
        ).fetchall()
    ]

    if not destination_codes:
        st.info("No destinations are available for this origin.")
        return

    destination_code = st.selectbox("Destination", destination_codes)
    option_count = st.selectbox("Number of options", [1, 2, 3])

    with st.form("compare_options_form"):
        st.caption(
            "For each option, enter the airline, proposed date, "
            "and scheduled departure time."
        )

        options = []

        for index in range(option_count):
            st.markdown(f"#### Option {index + 1}")

            airline_code = st.selectbox(
                "Marketing airline",
                airline_codes,
                key=f"airline_{index}",
            )
            proposed_date = st.date_input(
                "Proposed date",
                value=date.today(),
                key=f"date_{index}",
            )
            departure_time_input = st.time_input(
                "Scheduled departure time",
                value=time(15, 0),
                key=f"time_{index}",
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
        "Based on comparable 2025 flights. The proposed date selects "
        "the historical month; the departure time selects its window."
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
            origin_code,
            destination_code,
            option["airline_code"],
            option["proposed_date"],
            departure_time_hhmm,
        )

        with column:
            st.markdown(
                f"#### Option {index}: {option['airline_code']}"
            )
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

            st.metric("Cancellation rate", cancellation_display)
            st.caption(
                f"{result['cancellations']} of "
                f"{result['scheduled_flights']} scheduled flights canceled."
            )

            st.metric("30+ minute arrival-delay rate", delay_display)
            st.caption(
                f"{result['long_delays']} of "
                f"{result['recorded_arrivals']} recorded arrivals "
                "were delayed 30+ minutes."
            )
