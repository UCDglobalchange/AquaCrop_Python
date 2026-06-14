import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step03_pre_irrigation import run


class SoilProfile:
    def __init__(self):
        self.dzsum = np.array([0.1, 0.2, 0.3])
        self.dz = np.array([0.1, 0.1, 0.1])
        self.th_FC = np.array([0.30, 0.40, 0.50])
        self.th_WP = np.array([0.10, 0.20, 0.30])


class Step03PreIrrigationTest(unittest.TestCase):
    def test_applies_pre_irrigation_on_first_irrigated_crop_day(self):
        Compartment_WaterContent = np.array([0.20, 0.36, 0.10])
        state = DailyState(
            values={
                "growing_season": True,
                "IrrMethod": 4,
                "DAP": 0,
                "Zr": 0.25,
                "Compartment_WaterContent": Compartment_WaterContent,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "RootMin": 0.10,
                "Z_profile": SoilProfile(),
                "NetIrrSMT": 50,
                "crop_p_up": np.array([0.0, 0.5, 0.0, 0.0]),
            },
        )

        run(state, context)

        self.assertAlmostEqual(state.values["PreIrr_amount"], 5.0)
        self.assertAlmostEqual(state.values["Compartment_WaterContent"][0], 0.25)
        self.assertAlmostEqual(state.values["Compartment_WaterContent"][1], 0.36)
        self.assertAlmostEqual(state.values["Compartment_WaterContent"][2], 0.10)

    def test_sets_pre_irrigation_to_zero_outside_growing_season(self):
        state = DailyState(values={"growing_season": False})
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertFalse(state.values["PreIrr"])
        self.assertEqual(state.values["PreIrr_amount"], 0)


if __name__ == "__main__":
    unittest.main()
