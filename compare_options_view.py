from datetime import date, time
from display_labels import AIRLINE_LABELS, ORIGIN_CITIES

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


def render_compare_options(connection, get_summary, airport_labels=None):
    """Show route selectors, the comparison form, and historical results."""
    st.subheader("Compare Your Flight Options")
    st.caption(
        "Input the origin airport, destination airport(s), date(s), "
        "time(s), and airline(s) for one to three future flights you are "
        "considering. This feature then uses 2025 flights on the same route(s) "
        "and airline(s), in the same calendar month and scheduled departure "
        "window. Enter the departure time in the origin airport’s local time."
    )
    labels = airport_labels or {}

    origin = st.selectbox(
        "Choose your origin airport",
        list(ORIGIN_CITIES),
        index=None,
        placeholder="Choose an origin airport",
        format_func=lambda code: labels.get(code, code),
        key="compare_origin",
    )

    if origin is None:
        return

    route_rows = connection.execute(
        """
        SELECT DISTINCT destination_airport_code
        FROM flights
        WHERE origin_airport_code = ?
          AND flight_date >= DATE '2025-01-01'
          AND flight_date < DATE '2026-01-01'
          AND destination_airport_code IS NOT NULL
        ORDER BY destination_airport_code
        """,
        [origin],
    ).fetchall()

    destination_codes = [row[0] for row in route_rows]

    if not destination_codes:
        st.info("No destinations have scheduled flights from this airport.")
        return

    option_count = st.selectbox(
        "Number of flight options you'd like to compare to 2025 data:", [1, 2, 3]
    )
    options = []
    today = date.today()

    for index in range(option_count):
        st.markdown(f"#### Option {index + 1}")

        destination = st.selectbox(
            "Choose your destination airport",
            destination_codes,
            index=None,
            placeholder="Choose a destination",
            format_func=lambda code: labels.get(code, code),
            key=f"compare_destination_{origin}_{index}",
        )

        if destination is None:
            continue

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
            continue

        airline_code = st.selectbox(
            "Select an airline:",
            airline_codes,
            format_func=airline_label,
            key=f"compare_airline_{origin}_{destination}_{index}",
        )
        proposed_date = st.date_input(
            "Scheduled date:",
            value=today,
            min_value=today,
            key=f"compare_date_{index}",
        )
        departure_time_input = st.time_input(
            "Scheduled departure time:",
            value=time(15, 0),
            key=f"compare_time_{index}",
            format="12h",
        )

        options.append(
            {
                "destination": destination,
                "airline_code": airline_code,
                "proposed_date": proposed_date,
                "departure_time": departure_time_input,
            }
        )

    if not st.button("Compare options", disabled=len(options) != option_count):
        return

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
            option["destination"],
            option["airline_code"],
            option["proposed_date"],
            departure_time_hhmm,
        )

        with column:
            st.markdown(f"#### Option {index}: {airline_label(option['airline_code'])}")
            origin_label = labels.get(origin, origin)
            destination_code = option["destination"]
            destination_label = labels.get(destination_code, destination_code)
            st.caption(f"{origin_label} → {destination_label}")
            st.caption(
                f"{option['proposed_date'].strftime('%B')} 2025 · "
                f"{departure_window(departure_time_input)}"
            )

            if result["scheduled_flights"] == 0:
                st.info(
                    "No comparable flights in our 2025 data match "
                    "this route, airline, month, and departure window."
                )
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
            long_delays = result["long_delays"]
            verb = "was" if long_delays == 1 else "were"
            st.caption(
                f"{long_delays:,} of {result['recorded_arrivals']:,} "
                f"recorded arrivals {verb} at least 30 minutes late."
            )
