import unittest

import numpy as np

from aquacrop_pipeline.model_setup.calibration import prepare_calibrated_crop_parameters


class ModelSetupCalibrationTest(unittest.TestCase):
    def test_maps_calibration_vector_and_crop_file_values(self):
        par_names = [
            "GDDays_ToSenescence",
            "GDDays_ToMaturity",
            "GDDays_ToFlowering",
            "GDDays_YieldFormation",
            "Tbase",
            "PlantingDens",
            "CCx",
            "CGC",
            "CDC",
            "RootMax",
            "SmaxBotQuarter",
            "KcTop",
            "WP",
            "WPy",
            "HIo",
            "GDtranspLow",
            "P_up_Senescence",
            "CropTheat",
            "PollinationTempRange",
        ]
        cal_specs = [{"par": name} for name in par_names]
        calibration_x = [900, 800, 500, 300, 8, 75000, 0.9, 0.012, 0.006, 1.6, 0.45, 1.05, 33, 70, 0.48, 12, 0.7, 35, 5]
        crop_para = np.zeros(80)
        crop_para[7] = 35.0
        crop_para[9] = 0.55
        crop_para[10] = 0.25
        crop_para[11] = -3.0
        crop_para[12] = 0.5
        crop_para[13] = -2.0
        crop_para[15] = -4.0
        crop_para[17] = 0.85
        crop_para[25] = 10.0
        crop_para[40] = 0.5
        crop_para[67] = 120.0
        crop_para[68] = 850.0
        crop_para[72] = 180.0

        result = prepare_calibrated_crop_parameters(calibration_x, cal_specs, crop_para)

        self.assertEqual(result["GDDays_ToSenescence"], 800.0)
        self.assertEqual(result["GDDays_ToMaturity"], 800.0)
        self.assertEqual(result["GDDays_ToMaxRooting"], 800.0)
        self.assertEqual(result["GDDays_ToFlowering"], 500.0)
        self.assertEqual(result["PlantingDens"], 75000.0)
        self.assertEqual(result["KcTop"], 1.05)
        self.assertEqual(result["WPy"], 70.0)
        self.assertEqual(result["GDDays_ToEmergence"], 120.0)
        self.assertEqual(result["GDDLengthFlowering"], 180.0)
        self.assertEqual(result["Tupper"], 35.0)
        self.assertEqual(result["CropTcold"], 10.0)
        self.assertEqual(result["P_low_Expansion"], 0.25)
        self.assertEqual(result["P_up_Expansion_delta"], 2.2)
        self.assertEqual(result["P_up_Expansion"], 0.55)
        self.assertEqual(result["CCEffectEvapLate"], 0.5)

    def test_rejects_wrong_calibration_vector_length(self):
        with self.assertRaisesRegex(ValueError, "calibration_x length 1 != expected 2"):
            prepare_calibrated_crop_parameters([1.0], [{"par": "GDDays_ToSenescence"}, {"par": "GDDays_ToMaturity"}], np.zeros(80))


if __name__ == "__main__":
    unittest.main()
