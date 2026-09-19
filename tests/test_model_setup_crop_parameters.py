import unittest

import numpy as np

from aquacrop_pipeline.model_setup.crop_parameters import apply_customized_crop_parameters
from aquacrop_pipeline.model_setup.crop_parameters import prepare_crop_parameters_from_cro


class ModelSetupCropParametersTest(unittest.TestCase):
    def test_prepares_crop_parameters_from_official_cro_values(self):
        crop_para = np.zeros(80)
        crop_para[6] = 8.0
        crop_para[7] = 35.0
        crop_para[9] = 0.55
        crop_para[10] = 0.25
        crop_para[11] = -3.0
        crop_para[12] = 0.5
        crop_para[13] = -2.0
        crop_para[14] = 0.65
        crop_para[15] = -4.0
        crop_para[17] = 0.85
        crop_para[25] = 10.0
        crop_para[26] = 40.0
        crop_para[27] = 12.0
        crop_para[33] = 1.05
        crop_para[36] = 1.6
        crop_para[39] = 0.45
        crop_para[40] = 0.5
        crop_para[43] = 75000.0
        crop_para[48] = 0.9
        crop_para[59] = 33.0
        crop_para[60] = 70.0
        crop_para[62] = 48.0
        crop_para[67] = 120.0
        crop_para[68] = 850.0
        crop_para[69] = 900.0
        crop_para[70] = 800.0
        crop_para[71] = 500.0
        crop_para[72] = 180.0
        crop_para[73] = 0.012
        crop_para[74] = 0.006
        crop_para[75] = 300.0

        result = prepare_crop_parameters_from_cro(crop_para)

        self.assertEqual(result["GDDays_ToSenescence"], 800.0)
        self.assertEqual(result["GDDays_ToMaturity"], 800.0)
        self.assertEqual(result["GDDays_ToMaxRooting"], 800.0)
        self.assertEqual(result["Tbase"], 8.0)
        self.assertEqual(result["PlantingDens"], 75000.0)
        self.assertEqual(result["CCx"], 0.9)
        self.assertEqual(result["CGC"], 0.012)
        self.assertEqual(result["CDC"], 0.006)
        self.assertEqual(result["RootMax"], 1.6)
        self.assertEqual(result["SmaxBotQuarter"], 0.45)
        self.assertEqual(result["KcTop"], 1.05)
        self.assertEqual(result["WP"], 33.0)
        self.assertEqual(result["WPy"], 70.0)
        self.assertEqual(result["HIo"], 0.48)
        self.assertEqual(result["GDtranspLow"], 12.0)
        self.assertEqual(result["P_up_Senescence"], 0.65)
        self.assertEqual(result["CropTheat"], 40.0)
        self.assertEqual(result["PollinationTempRange"], 5)
        self.assertEqual(result["P_up_Expansion"], 0.55)
        self.assertEqual(result["P_low_Expansion"], 0.25)
        self.assertEqual(result["GDDays_ToEmergence"], 120.0)
        self.assertEqual(result["GDDLengthFlowering"], 180.0)

    def test_applies_only_explicit_customized_parameters(self):
        defaults = {"CCx": 0.9, "CGC": 0.012, "HIo": 0.48}

        result = apply_customized_crop_parameters(defaults, {"CCx": 0.8})

        self.assertEqual(result, {"CCx": 0.8, "CGC": 0.012, "HIo": 0.48})
        self.assertEqual(defaults["CCx"], 0.9)

    def test_rejects_unknown_customized_parameter(self):
        with self.assertRaisesRegex(KeyError, "Unknown customized crop parameter"):
            apply_customized_crop_parameters({"CCx": 0.9}, {"not_a_parameter": 1.0})

    def test_renamed_customizations_preserve_default_values_and_cro_array(self):
        crop_para = np.zeros(80)
        crop_para[27] = 12.0
        crop_para[39] = 0.011
        original = crop_para.copy()
        defaults = prepare_crop_parameters_from_cro(crop_para)
        customized = {
            "GDtranspLow": 10.0,
            "SmaxBotQuarter": 0.02,
            "PollinationTempRange": 6.0,
        }

        result = apply_customized_crop_parameters(defaults, customized)

        for name, value in customized.items():
            self.assertEqual(result[name], value)
        self.assertEqual(defaults["GDtranspLow"], 12.0)
        self.assertEqual(defaults["SmaxBotQuarter"], 0.011)
        self.assertEqual(defaults["PollinationTempRange"], 5)
        np.testing.assert_array_equal(crop_para, original)


if __name__ == "__main__":
    unittest.main()
