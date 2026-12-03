from database import get_connection


def departure_window_reliability(connection):
	"""Calculate flight reliability by departure window.

	Input: an open DuckDB connection.
	Output: a DataFrame with flight counts and reliability rates.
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
			100.0 * SUM(was_cancelled) / COUNT(*)
				AS cancellation_rate,
			100.0 * SUM(
				CASE 
					WHEN arrival_delay_minutes >= 30 THEN 1
					ELSE 0
				END
			) / NULLIF(COUNT(arrival_delay_minutes), 0)
				AS long_delay_rate
		FROM flights 
		GROUP BY departure_window
		"""
		).df()


def main():
	"""Print flight reliability results for verification.

	Input: none.
	Output: none. Prints the query results.
	"""

	connection = get_connection()
	print(departure_window_reliability(connection).to_string(index=False))
	connection.close()


if __name__ == "__main__":
	main()