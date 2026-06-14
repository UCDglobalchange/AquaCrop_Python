import subprocess
import sys
import tempfile
import unittest
import os
from pathlib import Path

import numpy as np
import pandas as pd


class RunCalibrationScriptTest(unittest.TestCase):
    def test_dry_run_builds_calibration_components(self):
        repo_root = Path(__file__).resolve().parents[1]
        script = repo_root / "run_calibration.py"
        with tempfile.TemporaryDirectory() as tmp:
            project_root = Path(tmp)
            input_root = project_root / "INPUT"
            calibration_root = input_root / "calibration"
            data_root = input_root / "DATA"
            climate_root = input_root / "climate"
            management_root = input_root / "management"
            output_root = project_root / "OUTPUT"
            config_root = project_root / "config"
            calibration_root.mkdir(parents=True)
            data_root.mkdir(parents=True)
            climate_root.mkdir(parents=True)
            management_root.mkdir(parents=True)
            output_root.mkdir(parents=True)
            config_root.mkdir(parents=True)

            cro_values = np.zeros(80)
            cro_values[48] = 0.9
            (data_root / "CustomCrop.CRO").write_text(
                "header\n" + "\n".join(str(value) for value in cro_values),
                encoding="utf-8",
            )
            pd.DataFrame(
                {
                    "Par": ["CCx"],
                    "crop_para_index": [48],
                    "default": [0.9],
                    "range": [0.2],
                }
            ).to_csv(calibration_root / "AquaCrop_Par_list.csv", index=False)
            pd.DataFrame(
                {
                    "location_index": ["56003"],
                    "start_year": [2000],
                    "end_year": [2002],
                }
            ).to_csv(calibration_root / "calibration_locations.csv", index=False)
            pd.DataFrame(
                {
                    "location_index": ["56003", "56003"],
                    "year": [2001, 2002],
                    "observed_yield": [7.8, 8.1],
                }
            ).to_csv(calibration_root / "observed_yield.csv", index=False)
            pd.DataFrame(
                {
                    "location_index": ["56003"],
                    "depth": [10],
                    "sand": [54.2],
                    "silt": [28.6],
                    "clay": [14.4],
                }
            ).to_csv(input_root / "soil_inputs.csv", index=False)
            pd.DataFrame(
                {"location_index": ["56003"], "planting_date": [130], "harvest_date": [290]}
            ).to_csv(input_root / "crop_calendar.csv", index=False)
            pd.DataFrame({"location_index": ["56003"], "irrigation_method": [0]}).to_csv(
                management_root / "irrigation_methods.csv", index=False
            )
            aquacrop_config_path = config_root / "aquacrop_input_config.py"
            aquacrop_config_path.write_text(
                f"""
from pathlib import Path
from aquacrop_pipeline.inputs import AquaCropInputPaths

PROJECT_ROOT = Path(r"{project_root}")
INPUT_ROOT = PROJECT_ROOT / "INPUT"
OUTPUT_ROOT = PROJECT_ROOT / "OUTPUT"
INPUT_PATHS = AquaCropInputPaths.from_input_root(INPUT_ROOT)
CLIMATE_START_YEAR = 1979
CROP_CALENDAR_CSV = INPUT_PATHS.crop_calendar_csv
IRRIGATION_METHOD_CSV = INPUT_ROOT / "management" / "irrigation_methods.csv"
SOIL_INPUT_CSV = INPUT_PATHS.soil_input_csv
CROP_FILE_NAME = "CustomCrop.CRO"
MANAGEMENT_CONFIG = {{
    "irrigation_method": None,
    "fert_or_not": False,
    "fertility_rate": None,
}}
""",
                encoding="utf-8",
            )
            config_path = config_root / "aquacrop_calibration_config.py"
            config_path.write_text(
                f"""
from calibration_pipeline.objective import location_mean_nrmse

DROP_FIRST_SIMULATION_YEAR = True
DEFAULT_RANGE_FRACTION = 0.3
OBJECTIVE_FUNCTION = location_mean_nrmse
Calibration_Job_Name = "CalibrationDemo"
SPOTPY_DBFORMAT = "csv"
""",
                encoding="utf-8",
            )

            env = os.environ.copy()
            env["AQUACROP_INPUT_CONFIG"] = str(aquacrop_config_path)
            env["AQUACROP_CALIBRATION_CONFIG"] = str(config_path)
            completed = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--dry-run",
                ],
                cwd=repo_root,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("Calibration dry run OK", completed.stdout)
            self.assertIn("parameters: 1", completed.stdout)
            self.assertIn("locations: 1", completed.stdout)
            self.assertIn("observations: 2", completed.stdout)
            self.assertIn("calibration_job_name: CalibrationDemo", completed.stdout)
            self.assertIn(str(output_root / "calibration"), completed.stdout)

    def test_old_calibration_job_field_is_not_used(self):
        import run_calibration

        Config = type("Config", (), {})
        setattr(Config, "SPOTPY_" + "DBNAME", "OldName")

        self.assertEqual(run_calibration._calibration_job_name(Config), "SCEUA_AquaCrop")


if __name__ == "__main__":
    unittest.main()
