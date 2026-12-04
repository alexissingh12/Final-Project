import unittest

from database import get_connection
from compare_options import get_comparable_flight_summary


class TestComparableFlightSummary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Open the project database once for these checks."""
        cls.connection = get_connection()

    @classmethod
    def tearDownClass(cls):
        """Close the project database after the checks."""
        cls.connection.close()

    def test_option_with_matching_flights(self):
        """Check counts and rates for a route with historical matches."""
        result = get_comparable_flight_summary(
            self.connection,
            "LAX",
            "DFW",
            "AA",
            "2025-03-15",
            1500,
        )

        self.assertEqual(result["scheduled_flights"], 186)
        self.assertEqual(result["cancellations"], 5)
        self.assertEqual(result["recorded_arrivals"], 180)
        self.assertEqual(result["long_delays"], 27)
        self.assertAlmostEqual(result["cancellation_rate"], 5 / 186)
        self.assertAlmostEqual(result["long_delay_rate"], 27 / 180)

    def test_option_with_no_matching_flights(self):
        """Check that no matches produce zero counts and missing rates."""
        result = get_comparable_flight_summary(
            self.connection,
            "DFW",
            "DEN",
            "B6",
            "2025-03-15",
            1500,
        )

        self.assertEqual(result["scheduled_flights"], 0)
        self.assertEqual(result["cancellations"], 0)
        self.assertEqual(result["recorded_arrivals"], 0)
        self.assertEqual(result["long_delays"], 0)
        self.assertIsNone(result["cancellation_rate"])
        self.assertIsNone(result["long_delay_rate"])


if __name__ == "__main__":
    unittest.main()
