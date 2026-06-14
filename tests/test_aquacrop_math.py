import unittest

import numpy as np

from aquacrop_pipeline.aquacrop_math import calculate_dap
from aquacrop_pipeline.aquacrop_math import cc_development_growth
from aquacrop_pipeline.aquacrop_math import first_day_exceed_threshold
from aquacrop_pipeline.aquacrop_math import growth_stage
from aquacrop_pipeline.aquacrop_math import roundc_int32
from aquacrop_pipeline.aquacrop_math import water_stress


class AquaCropMathTest(unittest.TestCase):
    def test_roundc_int32_uses_bankers_rounding_on_half_values(self):
        self.assertEqual(roundc_int32(2.5), np.int32(2))
        self.assertEqual(roundc_int32(3.5), np.int32(4))

    def test_first_day_exceed_threshold_returns_one_based_or_sentinel(self):
        self.assertEqual(first_day_exceed_threshold(np.array([1, 3, 5]), 3), 3)
        self.assertEqual(first_day_exceed_threshold(np.array([1, 3, 5]), 9), 4)

    def test_growth_stage_boundaries(self):
        self.assertEqual(growth_stage(5, 10, 20, 30), 1)
        self.assertEqual(growth_stage(15, 10, 20, 30), 2)
        self.assertEqual(growth_stage(25, 10, 20, 30), 3)
        self.assertEqual(growth_stage(35, 10, 20, 30), 4)

    def test_canopy_growth_is_bounded_by_ccx(self):
        self.assertLessEqual(cc_development_growth(0.01, 0.8, 0.2, 100), 0.8)

    def test_water_stress_returns_coefficients_and_thresholds(self):
        ks, p_up, p_lo = water_stress(
            np.array([0.2, 0.3, 0.4, 0.5]),
            np.array([0.8, 0.9, 1.0, 1.0]),
            1,
            True,
            12,
            np.array([-3.0, -2.0, -4.0, 1.0]),
            Dr=30,
            TimeEarlySenescence=5,
            et0=4,
            taw=100,
        )

        self.assertEqual(ks.shape, (5,))
        self.assertEqual(p_up.shape, (4,))
        self.assertEqual(p_lo.shape, (4,))
        self.assertTrue(np.all(ks >= 0))

    def test_calculate_dap_preserves_original_gdd_counting(self):
        result = calculate_dap(
            DAP=2,
            GDD_given=12,
            GDD_daily=np.array([5, 5, 5]),
            GDD=np.array([5, 10, 15]),
            DelayedDays=0,
        )

        self.assertEqual(result, 3)


if __name__ == "__main__":
    unittest.main()
