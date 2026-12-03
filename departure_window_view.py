import streamlit as st

from database import get_connection
from departure_windows import departure_window_reliability

def show_departure_window_view(connection, origin, destination, month=None, airline=None):
	"""Display long-delay rates by scheduled departure window."""

	results = departure_window_reliability(
		connection, origin, destination, month, airline
	)

	st.subheader("Flight Reliability by Departure Time")

	metric = st.radio(
		"Select a reliability metric:",
		["Cancellation Rate", "Long-Delay Rate"],
		horizontal=True
	)


	if metric == "Cancellation Rate":
		rate_column = "cancellation_rate"
	else:
		rate_column = "long_delay_rate"

	st.bar_chart(
		results,
		x="departure_window",
		y=rate_column,
		x_label="Scheduled Departure Window",
		y_label=metric + " (%)"
	)

	st.subheader("Underlying Flight Statistics")

	if metric == "Cancellation Rate":
		st.dataframe(
			results[[
				"departure_window",
				"scheduled_flights",
				"cancelled_flights",
				"cancellation_rate"
				]]
		)
	else:
		st.dataframe(
			results[[
				"departure_window",
				"scheduled_flights",
				"recorded_arrivals",
				"long_delays",
				"long_delay_rate"
			]]
		)


def main():
	"""Test the departure-window visualization."""

	connection = get_connection()

	show_departure_window_view(connection, "DFW", "DEN")

	connection.close()


if __name__ == "__main__":
		main()