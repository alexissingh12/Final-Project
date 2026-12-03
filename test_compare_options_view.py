import unittest
from datetime import time

from compare_options_view import departure_window


class TestDepartureWindow(unittest.TestCase):
    def test_shared_time_boundaries(self):
        """Check the four departure windows at their exact boundaries."""
        cases = [
            (time(5, 59), "before 6 a.m."),
            (time(6, 0), "6 a.m. to before noon"),
            (time(11, 59), "6 a.m. to before noon"),
            (time(12, 0), "noon to before 6 p.m."),
            (time(17, 59), "noon to before 6 p.m."),
            (time(18, 0), "6 p.m. onward"),
        ]

        for selected_time, expected_window in cases:
            with self.subTest(selected_time=selected_time):
                self.assertEqual(
                    departure_window(selected_time),
                    expected_window,
                )


if __name__ == "__main__":
    unittest.main()
