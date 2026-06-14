import unittest

from aquacrop_pipeline.yearly.growth_parameters import calculate_hi_linear
from aquacrop_pipeline.yearly.growth_parameters import calculate_higc
from aquacrop_pipeline.yearly.growth_parameters import prepare_year_growth_parameters


class YearlyGrowthParametersTest(unittest.TestCase):
    def test_calculates_hi_curve_parameters(self):
        higc = calculate_higc(40, 0.5, 0.01)
        t_lin_switch, d_hi_linear = calculate_hi_linear(40, 0.01, 0.5, higc)

        self.assertGreater(higc, 0)
        self.assertGreaterEqual(t_lin_switch, 0)
        self.assertGreater(d_hi_linear, 0)

    def test_prepares_growth_parameters_for_reference_co2_or_lower(self):
        result = prepare_year_growth_parameters(
            DaysYieldFormation=40,
            HIo=0.5,
            WP=30.0,
            WPy=80.0,
            CO2i=360.0,
            crop_para={57: 0.1, 61: 50.0, 63: 0.2, 64: 0.3, 65: 0.4, 66: 15.0},
        )

        expected_fco2 = (360.0 / 369.41) / (1 + (360.0 - 369.41) * 0.000138)
        self.assertEqual(result["CO2Ref"], 369.41)
        self.assertEqual(result["HIini"], 0.01)
        self.assertEqual(result["PercCCxHIfinal"], 0.05)
        self.assertEqual(result["fsink"], 0.5)
        self.assertEqual(result["ftype"], 0.5)
        self.assertAlmostEqual(result["fCO2"], expected_fco2)
        self.assertEqual(result["fExcess"], 0.1)
        self.assertEqual(result["dHI_anthe"], 0.2)
        self.assertEqual(result["HI_aCoeff"], 0.3)
        self.assertEqual(result["HI_bCoeff"], 0.4)
        self.assertEqual(result["DHImax"], 15.0)

    def test_caps_co2_adjustment_at_upper_bound(self):
        result = prepare_year_growth_parameters(
            DaysYieldFormation=40,
            HIo=0.5,
            WP=45.0,
            WPy=80.0,
            CO2i=2500.0,
            crop_para={57: 0.1, 61: 50.0, 63: 0.2, 64: 0.3, 65: 0.4, 66: 15.0},
        )

        self.assertEqual(result["ftype"], 0)
        self.assertEqual(result["fCO2"], 1.58)


if __name__ == "__main__":
    unittest.main()
