import unittest

import numpy as np

from aquacrop_pipeline.daily.context import DailyContext
from aquacrop_pipeline.daily.state import DailyState
from aquacrop_pipeline.daily.step04_drainage import run


class SoilProfile:
    def __init__(self):
        self.th_FC = np.array([0.30])
        self.th_SAT = np.array([0.50])
        self.dz = np.array([0.10])
        self.dzsum = np.array([0.10])
        self.Ksat = np.array([100.0])


class Step04DrainageTest(unittest.TestCase):
    def test_no_drainage_when_water_is_below_adjusted_field_capacity(self):
        state = DailyState(values={"Compartment_WaterContent": np.array([0.25]), "th_FC_adj": np.array([0.30])})
        context = DailyContext(
            day_num_year=1,
            values={"Z_profile": SoilProfile(), "roundc_int32": round},
        )

        run(state, context)

        np.testing.assert_allclose(state.values["Compartment_WaterContent"], np.array([0.25]))
        np.testing.assert_allclose(state.values["FluxOut"], np.array([0.0]))
        self.assertIn("tau", state.values)
        self.assertEqual(state.values["DeepPerc"], 0)

    def test_drains_water_above_adjusted_field_capacity(self):
        state = DailyState(values={"Compartment_WaterContent": np.array([0.40]), "th_FC_adj": np.array([0.30])})
        context = DailyContext(
            day_num_year=1,
            values={"Z_profile": SoilProfile(), "roundc_int32": round},
        )
        tau = round(100 * 0.0866 * (100.0**0.35)) / 100
        dthdt = tau * (0.50 - 0.30) * ((np.exp(0.40 - 0.30) - 1) / (np.exp(0.50 - 0.30) - 1))
        expected_th = 0.40 - dthdt
        expected_flux = dthdt * 0.10 * 1000

        run(state, context)

        np.testing.assert_allclose(state.values["Compartment_WaterContent"], np.array([expected_th]))
        np.testing.assert_allclose(state.values["FluxOut"], np.array([expected_flux]))
        self.assertAlmostEqual(state.values["DeepPerc"], expected_flux)


if __name__ == "__main__":
    unittest.main()
