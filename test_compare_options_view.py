import unittest
from datetime import time

from compare_options_view import departure_window


class TestDepartureWindow(unittest.TestCase):
    def test_shared_time_boundaries(self):
        """Check the four departure windows at their boundaries."""
        cases = [
            (time(5, 59), "Overnight"),
            (time(6, 0), "Morning"),
            (time(11, 59), "Morning"),
            (time(12, 0), "Afternoon"),
            (time(17, 59), "Afternoon"),
            (time(18, 0), "Evening"),
            (time(23, 59), "Evening"),
        ]

        for selected_time, expected_window in cases:
            with self.subTest(selected_time=selected_time):
                self.assertEqual(
                    departure_window(selected_time),
                    expected_window,
                )


if __name__ == "__main__":
    unittest.main()