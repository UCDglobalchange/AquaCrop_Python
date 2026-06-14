import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step07_infiltration import run


class SoilProfile:
    def __init__(self):
        self.Ksat = np.array([100.0])
        self.th_SAT = np.array([0.50])
        self.th_FC = np.array([0.30])
        self.dz = np.array([0.10])


class Step07InfiltrationTest(unittest.TestCase):
    def test_no_infiltration_leaves_water_content_unchanged(self):
        state = DailyState(
            values={
                "surface_storage": 0.0,
                "Compartment_WaterContent": np.array([0.30]),
                "Infl": 0.0,
                "growing_season": False,
                "Irr": 0.0,
                "Runoff": 0.0,
                "DeepPerc": 1.0,
                "FluxOut": np.array([0.0]),
                "tau": np.array([0.3]),
                "th_FC_adj": np.array([0.30]),
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "Z_profile": SoilProfile(),
                "FieldMngt_Bunds": False,
                "Management_BundHeight": 0.0,
                "Irr_efficiency": 100.0,
                "Soil_nComp": 1,
            },
        )

        run(state, context)

        np.testing.assert_allclose(state.values["Compartment_WaterContent"], np.array([0.30]))
        self.assertEqual(state.values["DeepPerc"], 1.0)
        self.assertEqual(state.values["Runoff"], 0.0)
        self.assertEqual(state.values["Infl"], 0.0)

    def test_infiltration_stores_water_in_top_compartment(self):
        state = DailyState(
            values={
                "surface_storage": 0.0,
                "Compartment_WaterContent": np.array([0.30]),
                "Infl": 10.0,
                "growing_season": False,
                "Irr": 0.0,
                "Runoff": 0.0,
                "DeepPerc": 1.0,
                "FluxOut": np.array([0.0]),
                "tau": np.array([0.3]),
                "th_FC_adj": np.array([0.30]),
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "Z_profile": SoilProfile(),
                "FieldMngt_Bunds": False,
                "Management_BundHeight": 0.0,
                "Irr_efficiency": 100.0,
                "Soil_nComp": 1,
            },
        )

        run(state, context)

        self.assertGreater(state.values["Compartment_WaterContent"][0], 0.30)
        self.assertGreaterEqual(state.values["DeepPerc"], 1.0)
        self.assertGreaterEqual(state.values["Runoff"], 0.0)
        self.assertLessEqual(state.values["Infl"], 10.0)


if __name__ == "__main__":
    unittest.main()
