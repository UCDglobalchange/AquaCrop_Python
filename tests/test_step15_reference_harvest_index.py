import math
import unittest

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step15_reference_harvest_index import run


class Step15ReferenceHarvestIndexTest(unittest.TestCase):
    def test_sets_hiref_to_zero_outside_growing_season(self):
        state = DailyState(values={"growing_season": False, "HIref": 0.4})
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertEqual(state.values["HIref"], 0)

    def test_updates_grain_reference_hi_after_flowering(self):
        state = DailyState(
            values={
                "growing_season": True,
                "DAP": 70,
                "DelayedDays": 2,
                "HIref": 0.0,
                "HI_final": 0.48,
                "CCiActual": 0.7,
                "CCxWithered": 0.8,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "DaysToFlowering": 50,
                "CropType": 2,
                "plant_Regrowth": False,
                "HIo": 0.50,
                "HIini": 0.01,
                "tLinSwitch": 25,
                "HIGC": 0.12,
                "dHILinear": 0.004,
                "DaysYieldFormation": 40,
                "epsilon_0": 2.22e-16,
                "PercCCxHIfinal": 0.05,
            },
        )
        hit = 70 + 1 - 2 - 50 - 1
        expected = (0.01 * 0.50) / (0.01 + (0.50 - 0.01) * math.exp(-0.12 * hit))

        run(state, context)

        self.assertTrue(state.values["YieldForm"])
        self.assertAlmostEqual(state.values["PctLagPhase"], 100 * (hit / 25))
        self.assertAlmostEqual(state.values["HIref"], expected)
        self.assertEqual(state.values["HI_final"], 0.48)

    def test_preserves_hi_final_before_harvest_index_starts(self):
        state = DailyState(
            values={
                "growing_season": True,
                "DAP": 10,
                "DelayedDays": 0,
                "HIref": 0.0,
                "HI_final": 0.50,
                "CCiActual": 0.0,
                "CCxWithered": 0.0,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "DaysToFlowering": 50,
                "CropType": 2,
                "plant_Regrowth": False,
                "HIo": 0.50,
                "HIini": 0.01,
                "tLinSwitch": 25,
                "HIGC": 0.12,
                "dHILinear": 0.004,
                "DaysYieldFormation": 40,
                "epsilon_0": 2.22e-16,
                "PercCCxHIfinal": 0.05,
            },
        )

        run(state, context)

        self.assertFalse(state.values["YieldForm"])
        self.assertEqual(state.values["HIref"], 0)
        self.assertEqual(state.values["PctLagPhase"], 0)
        self.assertEqual(state.values["HI_final"], 0.50)


if __name__ == "__main__":
    unittest.main()
