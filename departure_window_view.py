import streamlit as st

from database import get_connection
from departure_windows import departure_window_reliability

def show_departure_window_view(connection, origin, destination, month=None, airline=None):
	"""Display long-delay rates by scheduled departure window."""

	results = departure_window_reliability(
		connection, origin, destination, month, airline
	)

	st.subheader("Flight Reliability by Departure Time")

	st.bar_chart(
		results,
		x="departure_window",
		y="long_delay_rate"
	)


def main():
	"""Test the departure-window visualization."""

	connection = get_connection()

	show_departure_window_view(connection, "DFW", "DEN")

	connection.close()


if __name__ == "__main__":
		main()