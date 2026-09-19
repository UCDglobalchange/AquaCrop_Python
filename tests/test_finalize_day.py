import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.outputs import DailyOutputs
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.finalize_day import run


def root_zone_wc(*args):
    return (
        12.0,
        1.0,
        2.0,
        10.0,
        20.0,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
    )


class FinalizeDayTest(unittest.TestCase):
    def test_stores_daily_outputs_for_growing_season(self):
        state = DailyState(
            values={
                "growing_season": True,
                "B": 200.0,
                "harvest_index_adj": 0.5,
                "GDD_now": 1000.0,
                "crop_mature": False,
                "IrrNet": 2.0,
                "PreIrr_amount": 3.0,
                "Irr_net_cum": 10.0,
                "IrrMethod": 4,
                "Irr": 1.0,
                "Irr_cum": 4.0,
                "DAP": 30,
                "DelayedDays": 0,
                "DaysToEmergence": 5,
                "CCiActual": 0.4,
                "CC_NoWaterStress": 0.5,
                "Zr": 0.8,
                "Tr": 2.2,
                "Compartment_WaterContent": np.array([0.30, 0.31]),
                "EAct": 0.6,
                "TimeEarlySenescence": 0.0,
                "Tr_ratio": 0.9,
                "No_More_Crop": False,
                "Depletion": 0.0,
                "taw": 0.0,
            }
        )
        outputs = DailyOutputs(
            values={
                "CCiActual_sum": np.zeros(1),
                "B_sum": np.zeros(1),
                "HI_sum": np.zeros(1),
                "Yield_sum": np.zeros(1),
                "Zr_sum": np.zeros(1),
                "Tr_sum": np.zeros(1),
                "Compartment_WaterContent_sum": np.zeros((1, 2)),
                "EvaP_sum": np.zeros(1),
                "CC_NoWaterStress_sum": np.zeros(1),
                "TimeEarlySenescence_sum": np.zeros(1),
                "Tr_ratio_sum": np.zeros(1),
                "Wr_sum": np.zeros(1),
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "day": 1,
                "Fert_stress_GGCMI": 0.8,
                "GDDays_ToMaturity": 900.0,
                "root_zone_WC": root_zone_wc,
                "Z_profile": object(),
                "Soil_top_layer": 0.1,
                "RootMin": 0.1,
                "AnaeroPoint": 5.0,
                "roundc": round,
            },
        )

        run(state, context, outputs)

        self.assertAlmostEqual(state.values["Yield"], 0.8)
        self.assertTrue(state.values["crop_mature"])
        self.assertEqual(state.values["IrrNet"], 5.0)
        self.assertEqual(state.values["Irr_net_cum"], 13.0)
        self.assertEqual(state.values["IrrDay"], 5.0)
        self.assertEqual(state.values["IrrTot"], 13.0)
        self.assertEqual(outputs.values["Yield_sum"][0], 0.8)
        np.testing.assert_allclose(outputs.values["Compartment_WaterContent_sum"][0], np.array([0.30, 0.31]))


if __name__ == "__main__":
    unittest.main()
