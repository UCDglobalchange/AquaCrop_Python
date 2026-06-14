import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step09_germination import run


class SoilProfile:
    def __init__(self):
        self.dzsum = np.array([0.1, 0.2])
        self.dz = np.array([0.1, 0.1])
        self.th_FC = np.array([0.30, 0.30])
        self.th_WP = np.array([0.10, 0.10])


class Step09GerminationTest(unittest.TestCase):
    def test_germinates_when_seed_zone_water_exceeds_threshold(self):
        state = DailyState(
            values={
                "growing_season": True,
                "germination": False,
                "Delayed_GDDays": 0.0,
                "DelayedDays": 0,
                "Compartment_WaterContent": np.array([0.25, 0.25]),
                "DAP": 0,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "Z_profile": SoilProfile(),
                "RootMin": 0.1,
                "WC_Germ_Thr": 0.2,
                "Seedling": True,
                "GDD_daily": np.array([12.0]),
            },
        )

        run(state, context)

        self.assertTrue(state.values["germination"])
        self.assertTrue(state.values["Protected_Seed"])
        self.assertEqual(state.values["Delayed_GDDays"], 0.0)
        self.assertEqual(state.values["DelayedDays"], 0)

    def test_delays_development_when_seed_zone_water_is_too_low(self):
        state = DailyState(
            values={
                "growing_season": True,
                "germination": False,
                "Delayed_GDDays": 5.0,
                "DelayedDays": 2,
                "Compartment_WaterContent": np.array([0.11, 0.11]),
                "DAP": 0,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "Z_profile": SoilProfile(),
                "RootMin": 0.1,
                "WC_Germ_Thr": 0.2,
                "Seedling": False,
                "GDD_daily": np.array([12.0]),
            },
        )

        run(state, context)

        self.assertFalse(state.values["germination"])
        self.assertFalse(state.values["Protected_Seed"])
        self.assertEqual(state.values["Delayed_GDDays"], 17.0)
        self.assertEqual(state.values["DelayedDays"], 3)

    def test_resets_germination_state_outside_growing_season(self):
        state = DailyState(
            values={
                "growing_season": False,
                "germination": True,
                "Protected_Seed": True,
            }
        )
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertFalse(state.values["germination"])
        self.assertFalse(state.values["Protected_Seed"])


if __name__ == "__main__":
    unittest.main()
