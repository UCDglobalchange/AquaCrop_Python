import unittest

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step16_biomass_accumulation import run


class Step16BiomassAccumulationTest(unittest.TestCase):
    def test_accumulates_biomass_during_growing_season(self):
        state = DailyState(
            values={
                "growing_season": True,
                "DAP": 70,
                "DelayedDays": 2,
                "HIref": 0.25,
                "PctLagPhase": 50,
                "B": 100.0,
                "B_NS": 110.0,
                "CC_Adjusted_NoWaterStress": 0.8,
                "Tr": 3.0,
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "DaysToFlowering": 50,
                "CropType": 2,
                "crop_determinacy": True,
                "GDDays_YieldFormation": 300.0,
                "DaysYieldFormation": 30.0,
                "WP": 30.0,
                "WPy": 80.0,
                "ftype": 0.5,
                "fCO2": 1.2,
                "Kctrx_NS": 1.1,
                "ETo_today": 5.0,
                "KsCold": 0.9,
            },
        )
        wpadj = 30.0 * (1 - (1 - 80.0 / 100) * 0.5)
        wpadj = wpadj * (1 + 0.5 * (1.2 - 1))
        tr_pot_for_b = 1.1 * 0.8 * 5.0 * 0.9
        expected_db = wpadj * (3.0 / 5.0)
        expected_db_ns = wpadj * (tr_pot_for_b / 5.0)

        run(state, context)

        self.assertAlmostEqual(state.values["WPadj"], wpadj)
        self.assertAlmostEqual(state.values["dB"], expected_db)
        self.assertAlmostEqual(state.values["dB_NS"], expected_db_ns)
        self.assertAlmostEqual(state.values["B"], 100.0 + expected_db)
        self.assertAlmostEqual(state.values["B_NS"], 110.0 + expected_db_ns)

    def test_leaves_biomass_unchanged_outside_growing_season(self):
        state = DailyState(
            values={
                "growing_season": False,
                "B": 100.0,
                "B_NS": 110.0,
            }
        )
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertEqual(state.values["B"], 100.0)
        self.assertEqual(state.values["B_NS"], 110.0)
        self.assertNotIn("dB", state.values)


if __name__ == "__main__":
    unittest.main()
