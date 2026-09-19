import unittest

import numpy as np
import pandas as pd

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step02_root_development import run


def soil_profile():
    return pd.DataFrame(
        {
            "Layer": [1, 1],
            "dz": [0.1, 0.1],
            "dzsum": [0.1, 0.2],
            "Pene": [100.0, 100.0],
            "th_FC": [0.30, 0.30],
            "th_WP": [0.10, 0.10],
        }
    )


class Step02RootDevelopmentTest(unittest.TestCase):
    def test_sets_root_depth_to_zero_outside_growing_season(self):
        state = DailyState(values={"growing_season": False, "Zr": 0.4})
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertEqual(state.values["Zr"], 0)

    def test_seed_day_keeps_minimum_root_depth_when_germination_failed(self):
        state = DailyState(
            values={
                "growing_season": True,
                "day": 120,
                "planting_date": 120,
                "DAP": 0,
                "GDD_now": 15.0,
                "Delayed_GDDays": 0.0,
                "Zr": 0.0,
                "Tr_ratio": 1.0,
                "CCiActual": 0.0,
                "CC_NoWaterStress": 0.0,
                "germination": False,
                "SumWaBal_Tpot": 0.0,
                "SumWaBal_Tact": 0.0,
                "Compartment_WaterContent": np.array([0.30, 0.30]),
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "GDD": np.array([15.0]),
                "GDD_daily": np.array([15.0]),
                "RootMin": 0.10,
                "Pct_z_starting": 0.7,
                "half_GDDays_ToEmergence": 5.0,
                "GDDays_ToMaxRooting": 100.0,
                "RootMax": 1.0,
                "RootShape": 2.0,
                "Z_profile": soil_profile(),
                "Soil_nLayer": 1,
                "fshape_root_ws": -6.0,
                "P_up_stomata": 0.5,
                "KsShapeFactor_Stomata": 1.0,
                "SxTop": 0.04,
                "SxBot": 0.02,
                "water_table": False,
                "z_WT": 1.5,
            },
        )

        run(state, context)

        self.assertEqual(state.values["GDD_now"], 15.0)
        self.assertEqual(state.values["Zr"], 0.10)
        self.assertEqual(state.values["S_cor"], 1)


if __name__ == "__main__":
    unittest.main()
