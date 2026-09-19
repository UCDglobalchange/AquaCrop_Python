import tempfile
import unittest
from pathlib import Path

import numpy as np

from aquacrop_pipeline.inputs import AquaCropInputPaths
from aquacrop_pipeline.model_setup.soil_profile import calculate_sx_top_bottom
from aquacrop_pipeline.model_setup.soil_profile import prepare_soil_profile


class ModelSetupSoilProfileTest(unittest.TestCase):
    def test_named_quarter_extraction_parameters_preserve_derived_values(self):
        result = calculate_sx_top_bottom(SmaxTopQuarter=0.045, SmaxBotQuarter=0.011)

        np.testing.assert_allclose(result, (0.050666666666666665, 0.005333333333333333))

    def test_prepares_soil_profile_from_polaris_layers_and_sol_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_root = Path(tmp)
            data_dir = input_root / "DATA"
            data_dir.mkdir(parents=True)
            sol_lines = ["0 0 0 0 0 0"] * 8
            sol_lines.extend(
                [
                    "10 45 30 10 100 1",
                    "11 46 31 11 101 2",
                    "12 47 32 12 102 3",
                    "13 48 33 13 103 4",
                    "14 49 34 14 104 5",
                    "15 50 35 15 105 6",
                ]
            )
            (data_dir / "Loam.SOL").write_text("\n".join(sol_lines), encoding="utf-8")
            paths = AquaCropInputPaths.from_input_root(input_root)
            crop_para = np.zeros(80)
            crop_para[38] = 0.05

            result = prepare_soil_profile(
                sand_perc=[40.0] * 6,
                clay_perc=[20.0] * 6,
                silt_perc=[40.0] * 6,
                RootMax=0.6,
                SmaxBotQuarter=0.30,
                crop_para=crop_para,
                input_paths=paths,
                sol_cache={},
            )

            self.assertEqual(len(result["Z_profile"]), 12)
            self.assertEqual(result["Soil_nComp"], 12)
            self.assertEqual(result["Soil_nLayer"], 1)
            self.assertEqual(result["REW"], 0.0)
            self.assertEqual(result["CN"], 0.0)
            self.assertAlmostEqual(result["Z_profile"].th_SAT.iloc[0], 0.46)
            self.assertAlmostEqual(result["Z_profile"].th_FC.iloc[0], 0.31)
            self.assertAlmostEqual(result["Z_profile"].th_WP.iloc[0], 0.11)
            self.assertAlmostEqual(result["Compartment_WaterContent"][0], 0.31)
            self.assertEqual(result["texture_list"][0], "Loam")
            self.assertEqual(len(result["Soil_CRa"]), 12)
            self.assertEqual(len(result["Soil_CRb"]), 12)
            self.assertAlmostEqual(result["SxTop"], 0.00833333333333334)
            self.assertAlmostEqual(result["SxBot"], 0.3416666666666666)

    def test_uses_deepest_provided_soil_layer_below_last_depth(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_root = Path(tmp)
            data_dir = input_root / "DATA"
            data_dir.mkdir(parents=True)
            sol_lines = ["0 0 0 0 0 0"] * 8
            sol_lines.extend(
                [
                    "10 45 30 10 100 1",
                    "11 46 31 11 101 2",
                    "12 47 32 12 102 3",
                    "13 48 33 13 103 4",
                    "14 49 34 14 104 5",
                    "15 50 35 15 105 6",
                ]
            )
            (data_dir / "Loam.SOL").write_text("\n".join(sol_lines), encoding="utf-8")
            paths = AquaCropInputPaths.from_input_root(input_root)
            crop_para = np.zeros(80)
            crop_para[38] = 0.05

            result = prepare_soil_profile(
                sand_perc=[40.0] * 5,
                clay_perc=[20.0] * 5,
                silt_perc=[40.0] * 5,
                soil_depth_bounds=[(0, 0.05), (0.05, 0.15), (0.15, 0.3), (0.3, 0.6), (0.6, 1.0)],
                RootMax=1.2,
                SmaxBotQuarter=0.30,
                crop_para=crop_para,
                input_paths=paths,
                sol_cache={},
            )

            self.assertEqual(len(result["Z_profile"]), 12)
            self.assertEqual(result["texture_list"][-1], "Loam")


if __name__ == "__main__":
    unittest.main()
