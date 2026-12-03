from database import get_connection


def departure_window_reliability(
	connection, origin, destination, month=None, airline=None 
):
	"""Calculate flight reliability by scheduled departure window.

	Input: 
		connection: an open DuckDB connection.
		origin: origin airport code.
		destination: destination airport code.
		month: month number (1-12), or None for all of 2025.
		airline: marketing airline code, or None for all airlines.

	Output: a DataFrame with scheduled flight counts, cancellation counts, recorded arrival counts, long-delay counts, cancellation rates, and long-delay rates for each matching departure window. 

	Cancellation rates use all scheduled flights as the denominator.
	Long-delay rates use flights with recorded arrival delays.
	Both rates are expressed as proportions between 0 and 1.
	Rates are converted to percentages for dispay in Streamlit.
	"""
	return connection.execute(
		"""
		SELECT
			CASE
				WHEN scheduled_departure_time < 600 THEN 'Overnight'
				WHEN scheduled_departure_time < 1200 THEN 'Morning'
				WHEN scheduled_departure_time < 1800 THEN 'Afternoon'
				ELSE 'Evening'
			END AS departure_window,
			COUNT(*) AS scheduled_flights,
			SUM(was_cancelled) AS cancelled_flights,
			COUNT(arrival_delay_minutes) AS recorded_arrivals,
			SUM(
				CASE 
					WHEN arrival_delay_minutes >= 30 THEN 1
					ELSE 0
				END
			) AS long_delays,
			1.0 * SUM(was_cancelled) / COUNT(*)
				AS cancellation_rate,
			1.0 * SUM(
				CASE 
					WHEN arrival_delay_minutes >= 30 THEN 1
					ELSE 0
				END
			) / NULLIF(COUNT(arrival_delay_minutes), 0)
				AS long_delay_rate
		FROM flights 
		WHERE origin_airport_code = ?
			AND destination_airport_code = ?
			AND (? IS NULL OR MONTH(flight_date) = ?)
			AND (? IS NULL OR marketing_airline_code = ?)
		GROUP BY departure_window
		""",
		[origin, destination, month, month, airline, airline],
		).df()


def main():
	"""Print reliability results for DFW to DEN in January.

	Input: none.
	Output: none. Prints the query results.
	"""

	connection = get_connection()

	print(
		departure_window_reliability(
			connection, "DFW", "DEN", 1
		).to_string(index=False))
	connection.close()


if __name__ == "__main__":
	main()