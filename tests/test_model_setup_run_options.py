import math
import unittest

from aquacrop_pipeline.model_setup.run_options import prepare_run_options


class ModelSetupRunOptionsTest(unittest.TestCase):
    def test_prepares_fertility_stress_when_enabled(self):
        result = prepare_run_options(irrigation_method=4, Fert_rate=120.0, Fert_or_not=True)

        expected = 1 - 0.919039 * math.exp(-0.00686265 * 120.0 - 0.378409)
        self.assertAlmostEqual(result["Fert_stress_GGCMI"], expected)
        self.assertEqual(result["IrrMethod"], 4)

    def test_prepares_no_fertility_stress_for_rainfed(self):
        result = prepare_run_options(irrigation_method=0, Fert_rate=0.0, Fert_or_not=False)

        self.assertEqual(result["Fert_stress_GGCMI"], 1)
        self.assertEqual(result["IrrMethod"], 0)


if __name__ == "__main__":
    unittest.main()
