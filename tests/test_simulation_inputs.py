import unittest

import pandas as pd

from aquacrop_pipeline.simulation_inputs import get_location_fertility_rate
from aquacrop_pipeline.simulation_inputs import get_location_metadata_row
from aquacrop_pipeline.simulation_inputs import get_state_name


class SimulationInputsTest(unittest.TestCase):
    def test_gets_location_metadata_row(self):
        location_metadata = pd.DataFrame({"location_index": ["17075"], "window_start": [2000]})

        row = get_location_metadata_row(location_metadata, "17075")

        self.assertEqual(row.window_start, 2000)

    def test_raises_for_missing_location(self):
        location_metadata = pd.DataFrame({"location_index": ["17075"]})

        with self.assertRaisesRegex(ValueError, "Missing location metadata"):
            get_location_metadata_row(location_metadata, "99999")

    def test_gets_state_name_from_fips(self):
        self.assertEqual(get_state_name("17"), "Illinois")
        self.assertEqual(get_state_name("99"), "99")

    def test_gets_fertility_rate_from_table_or_explicit_value(self):
        fert_rates = pd.DataFrame({"Region_name": ["Illinois"], "Total_Fert": [42.5]})

        self.assertEqual(get_location_fertility_rate("17075", fert_rates=fert_rates), 42.5)
        self.assertEqual(get_location_fertility_rate("17075", explicit_rate=12.0, fert_rates=fert_rates), 12.0)


if __name__ == "__main__":
    unittest.main()
