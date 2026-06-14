import os
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from aquacrop_pipeline.inputs import AquaCropInputPaths
from aquacrop_pipeline.inputs import get_year_co2
from aquacrop_pipeline.inputs import load_co2_table
from aquacrop_pipeline.inputs import load_location_climate_arrays
from aquacrop_pipeline.inputs import load_location_metadata
from aquacrop_pipeline.inputs import load_crop_parameters
from aquacrop_pipeline.inputs import load_fertility_rates
from aquacrop_pipeline.inputs import load_soil_hydraulic_properties
from aquacrop_pipeline.inputs import load_soil_rew_cn
from aquacrop_pipeline.inputs import load_state_yield_csv


class InputLayerTest(unittest.TestCase):
    def test_paths_can_be_built_from_environment(self):
        old_env = os.environ.copy()
        try:
            os.environ["AQUACROP_INPUT_ROOT"] = r"C:\ac\inputs"

            paths = AquaCropInputPaths.from_environment()

            self.assertEqual(paths.input_root, Path(r"C:\ac\inputs"))
            self.assertEqual(paths.aquacrop_data_subdir, Path(r"C:\ac\inputs\DATA"))
            self.assertEqual(paths.climate_dir, Path(r"C:\ac\inputs\climate"))
            self.assertEqual(paths.fertility_dir, Path(r"C:\ac\inputs\fertility"))
            self.assertEqual(paths.yield_data_dir, Path(r"C:\ac\inputs\yield"))
            self.assertEqual(paths.soil_input_csv, Path(r"C:\ac\inputs\soil_inputs.csv"))
            self.assertEqual(paths.crop_calendar_csv, Path(r"C:\ac\inputs\crop_calendar.csv"))
            self.assertEqual(paths.customized_parameters_csv, Path(r"C:\ac\inputs\customized_parameters.csv"))
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_paths_default_to_project_input_folder(self):
        old_env = os.environ.copy()
        try:
            os.environ.pop("AQUACROP_INPUT_ROOT", None)
            with tempfile.TemporaryDirectory() as tmp:
                repo_root = Path(tmp) / "AC_github"

                paths = AquaCropInputPaths.from_environment(repo_root=repo_root)

                self.assertEqual(paths.input_root, repo_root / "INPUT")
                self.assertEqual(paths.climate_dir, repo_root / "INPUT" / "climate")
                self.assertEqual(paths.aquacrop_data_subdir, repo_root / "INPUT" / "DATA")
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_loads_core_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "DATA"
            climate_dir = root / "climate"
            fert_dir = root / "fertility"
            yield_dir = root / "yield"
            for path in (data_dir, climate_dir, fert_dir, yield_dir):
                path.mkdir(parents=True)

            (data_dir / "MaizeGDD.CRO").write_text("header\n1\n2\n3\n", encoding="utf-8")
            pd.DataFrame({"location_index": ["001"], "window_start": [2000]}).to_csv(
                root / "location_metadata.csv", index=False
            )
            pd.DataFrame({"Region_name": ["Test"], "Total_Fert": [42]}).to_csv(
                fert_dir / "df_Fert_US.csv", index=False
            )
            pd.DataFrame({"state_fips_code": [1], "county_code": [1], "Value": [100]}).to_csv(
                yield_dir / "Corn_TS_county.csv", index=False
            )

            paths = AquaCropInputPaths.from_input_root(root)

            np.testing.assert_array_equal(load_crop_parameters(paths), np.array([1.0, 2.0, 3.0]))
            self.assertEqual(load_location_metadata(paths).iloc[0]["location_index"], "001")
            self.assertEqual(load_fertility_rates(paths).iloc[0]["Total_Fert"], 42)
            self.assertEqual(load_state_yield_csv(paths, "TS").iloc[0]["Value"], 100)

    def test_loads_user_selected_crop_parameter_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "DATA"
            data_dir.mkdir(parents=True)
            (data_dir / "CustomCrop.CRO").write_text("header\n4\n5\n6\n", encoding="utf-8")
            paths = AquaCropInputPaths.from_input_root(root)

            np.testing.assert_array_equal(
                load_crop_parameters(paths, crop_file_name="CustomCrop.CRO"),
                np.array([4.0, 5.0, 6.0]),
            )

    def test_loads_user_selected_co2_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_root = Path(tmp)
            data_dir = input_root / "DATA"
            data_dir.mkdir(parents=True)
            (data_dir / "Custom.CO2").write_text("h1\nh2\nh3\n2000 410\n2001 411\n", encoding="utf-8")
            paths = AquaCropInputPaths.from_input_root(input_root)

            co2 = load_co2_table(paths, co2_file_name="Custom.CO2")

            self.assertEqual(get_year_co2(co2, 2001, co2_file_name="Custom.CO2"), 411.0)
            with self.assertRaisesRegex(ValueError, "Custom.CO2"):
                get_year_co2(co2, 1999, co2_file_name="Custom.CO2")

    def test_loads_climate_arrays(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_root = Path(tmp)
            climate_dir = input_root / "climate"
            climate_dir.mkdir()
            np.save(climate_dir / "001_tmmn.npy", np.array([[1.0]]))
            np.save(climate_dir / "001_tmmx.npy", np.array([[2.0]]))
            np.save(climate_dir / "001_pr.npy", np.array([[1.234]]))
            np.save(climate_dir / "001_pet.npy", np.array([[4.567]]))
            paths = AquaCropInputPaths.from_input_root(input_root)

            climate = load_location_climate_arrays(paths, "001")

            np.testing.assert_array_equal(climate.tmin, np.array([[1.0]]))
            np.testing.assert_array_equal(climate.tmax, np.array([[2.0]]))
            np.testing.assert_array_equal(climate.precp, np.array([[1.23]]))
            np.testing.assert_array_equal(climate.ETo, np.array([[4.57]]))

    def test_loads_co2_and_soil_surface_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_root = Path(tmp)
            data_dir = input_root / "DATA"
            data_dir.mkdir(parents=True)
            (data_dir / "RCP4-5.CO2").write_text("h1\nh2\nh3\n2000 370\n2001 371\n", encoding="utf-8")
            sol_lines = ["0 0 0 0 0 0"] * 8
            sol_lines.extend(
                [
                    "10 45 30 10 100 1",
                    "11 46 31 11 101 2",
                    "12 47 32 12 102 3",
                ]
            )
            (data_dir / "Loam.SOL").write_text("\n".join(sol_lines), encoding="utf-8")
            paths = AquaCropInputPaths.from_input_root(input_root)

            co2 = load_co2_table(paths)
            self.assertEqual(get_year_co2(co2, 2001), 371.0)
            self.assertEqual(load_soil_rew_cn(paths, "Loam"), (0.0, 0.0))
            soil = load_soil_hydraulic_properties(paths, "Loam")
            np.testing.assert_allclose(soil.th_sat, np.array([0.45, 0.46, 0.47]))
            np.testing.assert_allclose(soil.th_fc, np.array([0.30, 0.31, 0.32]))
            np.testing.assert_allclose(soil.th_wp, np.array([0.10, 0.11, 0.12]))
            np.testing.assert_allclose(soil.ksat, np.array([100.0, 101.0, 102.0]))
            np.testing.assert_allclose(soil.penetrability, np.array([1.0, 2.0, 3.0]))


if __name__ == "__main__":
    unittest.main()
