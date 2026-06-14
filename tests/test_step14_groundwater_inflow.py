import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step14_groundwater_inflow import run


class SoilProfile:
    def __init__(self):
        self.zMid = np.array([0.05, 0.15, 0.25])
        self.th_SAT = np.array([0.45, 0.40, 0.35])
        self.dz = np.array([0.1, 0.1, 0.1])


class Step14GroundwaterInflowTest(unittest.TestCase):
    def test_computes_groundwater_inflow_inside_soil_profile(self):
        state = DailyState(
            values={
                "wt_in_soil": True,
                "z_WT": 0.12,
                "Z_profile": SoilProfile(),
                "Soil_nComp": 3,
                "Compartment_WaterContent": np.array([0.40, 0.30, 0.20]),
            }
        )
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertAlmostEqual(state.values["GwIn"], 75.0)

    def test_sets_groundwater_inflow_to_zero_when_water_table_absent(self):
        state = DailyState(
            values={
                "wt_in_soil": False,
                "z_WT": 0.12,
                "Z_profile": SoilProfile(),
                "Soil_nComp": 3,
                "Compartment_WaterContent": np.array([0.40, 0.30, 0.20]),
            }
        )
        context = DailyContext(day_num_year=1)

        run(state, context)

        self.assertEqual(state.values["GwIn"], 0)


if __name__ == "__main__":
    unittest.main()
