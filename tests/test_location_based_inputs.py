import tempfile
import unittest
from pathlib import Path

import pandas as pd

from aquacrop_pipeline.simulation_inputs import get_location_crop_calendar
from aquacrop_pipeline.simulation_inputs import get_location_irrigation_method
from aquacrop_pipeline.simulation_inputs import get_location_soil_inputs


class LocationBasedInputsTest(unittest.TestCase):
    def test_uses_explicit_crop_calendar_dates_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            calendar_path = Path(tmp) / "calendar.csv"
            pd.DataFrame(
                {"location_index": ["A"], "planting_date": [120], "harvest_date": [280]}
            ).to_csv(calendar_path, index=False)

            planting_date, harvest_date = get_location_crop_calendar(
                "A",
                crop_calendar_csv=calendar_path,
                planting_date=130,
                harvest_date=290,
            )

            self.assertEqual((planting_date, harvest_date), (130, 290))

    def test_reads_crop_calendar_csv_when_dates_are_not_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            calendar_path = Path(tmp) / "calendar.csv"
            pd.DataFrame(
                {"location_index": ["A"], "planting_date": [120], "harvest_date": [280]}
            ).to_csv(calendar_path, index=False)

            planting_date, harvest_date = get_location_crop_calendar(
                "A",
                crop_calendar_csv=calendar_path,
            )

            self.assertEqual((planting_date, harvest_date), (120, 280))

    def test_reads_location_irrigation_method_when_not_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            irrigation_path = Path(tmp) / "irrigation_methods.csv"
            pd.DataFrame(
                {"location_index": ["56003", "17075"], "irrigation_method": [4, 0]}
            ).to_csv(irrigation_path, index=False)

            method = get_location_irrigation_method("56003", irrigation_method_csv=irrigation_path)

            self.assertEqual(method, 4)

    def test_uses_explicit_irrigation_method_first(self):
        method = get_location_irrigation_method(
            "56003",
            irrigation_method_csv=Path("unused.csv"),
            irrigation_method=0,
        )

        self.assertEqual(method, 0)

    def test_requires_soil_depth_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            soil_path = Path(tmp) / "soil.csv"
            pd.DataFrame(
                {"location_index": ["A"], "sand": [40.0], "clay": [20.0], "silt": [40.0]}
            ).to_csv(soil_path, index=False)

            with self.assertRaisesRegex(ValueError, "depth"):
                get_location_soil_inputs("A", soil_csv=soil_path)

    def test_reads_soil_bottom_depths_as_profile_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            soil_path = Path(tmp) / "soil.csv"
            pd.DataFrame(
                {
                    "location_index": ["56003", "56003", "56003", "56003", "56003"],
                    "depth": [10, 30, 50, 60, 100],
                    "sand": [54.2, 52.0, 51.9, 51.7, 53.7],
                    "silt": [28.6, 28.2, 27.6, 26.7, 26.2],
                    "clay": [14.4, 16.0, 17.6, 18.2, 16.8],
                }
            ).to_csv(soil_path, index=False)

            soil = get_location_soil_inputs("56003", soil_csv=soil_path)

            self.assertEqual(
                soil["soil_depth_bounds"],
                [(0.0, 0.1), (0.1, 0.3), (0.3, 0.5), (0.5, 0.6), (0.6, 1.0)],
            )
            self.assertEqual(soil["sand_perc"].tolist(), [54.2, 52.0, 51.9, 51.7, 53.7])

    def test_rejects_non_increasing_soil_bottom_depths(self):
        with tempfile.TemporaryDirectory() as tmp:
            soil_path = Path(tmp) / "soil.csv"
            pd.DataFrame(
                {
                    "location_index": ["56003", "56003"],
                    "depth": [30, 10],
                    "sand": [54.2, 52.0],
                    "silt": [28.6, 28.2],
                    "clay": [14.4, 16.0],
                }
            ).to_csv(soil_path, index=False)

            with self.assertRaisesRegex(ValueError, "strictly increasing"):
                get_location_soil_inputs("56003", soil_csv=soil_path)


if __name__ == "__main__":
    unittest.main()
