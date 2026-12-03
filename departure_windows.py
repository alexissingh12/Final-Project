from database import get_connection


def departure_window_counts(connection):
	"""Count scheduled flights by departure window.

	Input: an open DuckDB connection.
	Output: a DataFrame with scheduled flight counts by departure window.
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
			COUNT(*) AS scheduled_flights
		FROM flights 
		GROUP BY departure_window
		"""
		).df()


def main():
	connection = get_connection()
	print(departure_window_counts(connection))
	connection.close()


if __name__ == "__main__":
	main()