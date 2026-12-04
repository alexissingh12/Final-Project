import unittest
from datetime import time

from compare_options_view import airline_label, departure_window


class TestAirlineLabel(unittest.TestCase):
    def test_airline_names_include_the_code(self):
        expected_labels = {
            "AA": "American Airlines (AA)",
            "AS": "Alaska Airlines (AS)",
            "B6": "JetBlue (B6)",
            "DL": "Delta Air Lines (DL)",
            "F9": "Frontier Airlines (F9)",
            "G4": "Allegiant Air (G4)",
            "HA": "Hawaiian Airlines (HA)",
            "NK": "Spirit Airlines (NK)",
            "UA": "United Airlines (UA)",
            "WN": "Southwest Airlines (WN)",
        }

        for airline_code, expected_label in expected_labels.items():
            with self.subTest(airline_code=airline_code):
                self.assertEqual(
                    airline_label(airline_code),
                    expected_label,
                )


class TestDepartureWindow(unittest.TestCase):
    def test_shared_time_boundaries(self):
        """Check the four departure windows at their boundaries."""
        cases = [
            (time(5, 59), "Overnight (before 6 a.m.)"),
            (time(6, 0), "Morning (6 a.m.–noon)"),
            (time(11, 59), "Morning (6 a.m.–noon)"),
            (time(12, 0), "Afternoon (noon–6 p.m.)"),
            (time(17, 59), "Afternoon (noon–6 p.m.)"),
            (time(18, 0), "Evening (6 p.m. onward)"),
            (time(23, 59), "Evening (6 p.m. onward)"),
        ]

        for selected_time, expected_window in cases:
            with self.subTest(selected_time=selected_time):
                self.assertEqual(
                    departure_window(selected_time),
                    expected_window,
                )


if __name__ == "__main__":
    unittest.main()
