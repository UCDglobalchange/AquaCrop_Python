import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step01_groundwater_adjustment import run


class SoilProfile:
    def __init__(self):
        self.th_SAT = np.array([0.45, 0.46, 0.47])
        self.th_FC = np.array([0.20, 0.30, 0.35])
        self.zMid = np.array([0.05, 0.15, 0.25])


class Step01GroundwaterAdjustmentTest(unittest.TestCase):
    def test_uses_field_capacity_when_water_table_is_absent(self):
        z_profile = SoilProfile()
        state = DailyState(
            values={
                "water_table": False,
                "Z_profile": z_profile,
                "Compartment_WaterContent": np.array([0.10, 0.20, 0.30]),
            }
        )
        context = DailyContext(day_num_year=1, values={"dz_num": 3, "z_WT": 0.18, "dz": [0.1] * 3})

        run(state, context)

        np.testing.assert_allclose(state.values["th_FC_adj"], z_profile.th_FC)
        np.testing.assert_allclose(state.values["Compartment_WaterContent"], np.array([0.10, 0.20, 0.30]))

    def test_adjusts_soil_water_for_shallow_groundwater(self):
        z_profile = SoilProfile()
        state = DailyState(
            values={
                "water_table": True,
                "Z_profile": z_profile,
                "Compartment_WaterContent": np.array([0.10, 0.20, 0.30]),
            }
        )
        context = DailyContext(day_num_year=1, values={"dz_num": 3, "z_WT": 0.18, "dz": [0.1] * 3})

        run(state, context)

        np.testing.assert_allclose(state.values["Compartment_WaterContent"], np.array([0.10, 0.20, 0.47]))
        expected = np.array([0.20, 0.30, 0.35])
        x_adj_fc0 = (10 ** (2 + 0.3 * ((0.20 - 10) / 20))) / 100
        expected[0] += ((0.45 - 0.20) / (x_adj_fc0**2)) * ((x_adj_fc0 - 0.13) ** 2)
        expected[1] += ((0.46 - 0.30) / (2.0**2)) * ((2.0 - 0.03) ** 2)
        np.testing.assert_allclose(state.values["th_FC_adj"], expected)


if __name__ == "__main__":
    unittest.main()
