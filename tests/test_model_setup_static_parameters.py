import unittest

import numpy as np

from aquacrop_pipeline.model_setup.static_parameters import prepare_static_model_parameters


class ModelSetupStaticParametersTest(unittest.TestCase):
    def test_prepares_static_model_parameters(self):
        crop_para = np.zeros(80)
        crop_para[2] = 2
        crop_para[3] = 1
        crop_para[18] = 7
        crop_para[34] = 0.3
        crop_para[35] = 0.15
        crop_para[37] = 1.7
        crop_para[41] = 6.0
        crop_para[44] = 0.012
        crop_para[56] = 1

        result = prepare_static_model_parameters(
            crop_para=crop_para,
            plant_pop=80000,
            GDDays_ToEmergence=120,
            P_up_Expansion=0.25,
            P_up_stomata=0.5,
            P_up_Senescence=1.2,
            P_up_Pollination=-0.1,
            P_low_Expansion=0.3,
            KsShapeFactor_Expansion=-3,
            KsShapeFactor_Stomata=-2,
            KsShapeFactor_Senescence=-4,
        )

        self.assertEqual(result["GDDMethod"], 2)
        self.assertEqual(result["CropType"], 2)
        self.assertEqual(result["Seedling"], True)
        self.assertEqual(result["Protected_Seed"], False)
        self.assertEqual(result["Irr_Schedule"], [10] * 149)
        self.assertEqual(result["Irr_efficiency"], 100)
        self.assertEqual(result["Soil_AdjCN"], True)
        self.assertEqual(result["water_table"], False)
        self.assertEqual(result["dz_num"], 12)
        self.assertEqual(result["with_beta"], True)
        self.assertEqual(result["beta"], 12)
        np.testing.assert_allclose(result["crop_p_up"], np.array([0.25, 0.5, 1.0, 0.0]))
        np.testing.assert_allclose(result["crop_p_lo"], np.array([0.3, 1.0, 1.0, 1.0]))
        np.testing.assert_allclose(result["fshape_w"], np.array([-3.0, -2.0, -4.0, 1.0]))
        self.assertEqual(result["AnaeroPoint"], 7)
        self.assertEqual(result["RootShape"], 1.7)
        self.assertEqual(result["half_GDDays_ToEmergence"], 60)
        self.assertEqual(result["RootMin"], 0.15)
        self.assertEqual(result["CCo"], 0.0048)
        self.assertEqual(result["CD_CGC"], 0.012)
        self.assertEqual(result["KcDecline"], 0.3)
        self.assertEqual(result["crop_determinacy"], 1)
        self.assertEqual(result["surface_storage"], 0)
        self.assertEqual(result["CR_power_x"], 16)
        self.assertEqual(result["WC_Germ_Thr"], 0.2)


if __name__ == "__main__":
    unittest.main()
