import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step08_capillary_rise import run


class SoilProfile:
    def __init__(self):
        self.dz = np.array([0.10])
        self.dzsum = np.array([0.10])
        self.zMid = np.array([0.05])
        self.Ksat = np.array([100.0])
        self.th_WP = np.array([0.10])
        self.th_FC = np.array([0.30])


class Step08CapillaryRiseTest(unittest.TestCase):
    def test_sets_capillary_rise_to_zero_without_water_table(self):
        state = DailyState(
            values={
                "water_table": False,
                "Compartment_WaterContent": np.array([0.20]),
                "CrTot": 5.0,
                "FluxOut": np.array([0.0]),
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "Z_profile": SoilProfile(),
                "z_WT": 0.06,
                "Soil_CRa": np.array([1.0]),
                "Soil_CRb": np.array([np.log(0.01)]),
                "CR_power_x": 1.0,
                "th_FC_adj": np.array([0.30]),
            },
        )

        run(state, context)

        self.assertEqual(state.values["CrTot"], 0)
        np.testing.assert_allclose(state.values["Compartment_WaterContent"], np.array([0.20]))

    def test_adds_capillary_rise_to_bottom_compartment(self):
        state = DailyState(
            values={
                "water_table": True,
                "Compartment_WaterContent": np.array([0.20]),
                "CrTot": 0.0,
                "FluxOut": np.array([0.0]),
            }
        )
        context = DailyContext(
            day_num_year=1,
            values={
                "Z_profile": SoilProfile(),
                "z_WT": 0.06,
                "Soil_CRa": np.array([1.0]),
                "Soil_CRb": np.array([np.log(0.01)]),
                "CR_power_x": 1.0,
                "th_FC_adj": np.array([0.30]),
            },
        )

        run(state, context)

        self.assertAlmostEqual(state.values["CrTot"], 0.5)
        np.testing.assert_allclose(state.values["Compartment_WaterContent"], np.array([0.205]))


if __name__ == "__main__":
    unittest.main()
