import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from aquacrop_pipeline.inputs import AquaCropInputPaths
from aquacrop_pipeline.inputs import load_crop_parameters
from calibration_pipeline import build_simulation_jobs
from calibration_pipeline import load_calibration_locations
from calibration_pipeline import load_calibration_specs
from calibration_pipeline import load_observed_yield
from calibration_pipeline.objective import location_mean_nrmse
from calibration_pipeline.runner import parameter_vector_to_calibrated_crop_para
from calibration_pipeline.runner import run_parameter_set


class CalibrationEndToEndTest(unittest.TestCase):
    def test_parameter_set_evaluation_from_input_files_to_objective(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_root = Path(tmp) / "INPUT"
            calibration_root = input_root / "calibration"
            data_root = input_root / "DATA"
            management_root = input_root / "management"
            calibration_root.mkdir(parents=True)
            data_root.mkdir(parents=True)
            management_root.mkdir(parents=True)

            crop_values = np.zeros(80)
            crop_values[48] = 0.9
            (data_root / "MaizeGDD.CRO").write_text(
                "header\n" + "\n".join(str(value) for value in crop_values),
                encoding="utf-8",
            )
            pd.DataFrame(
                {
                    "Par": ["CCx"],
                    "crop_para_index": [48],
                    "default": [0.9],
                    "range": [0.2],
                    "abs_lo_bound": [0.0],
                    "abs_up_bound": [1.0],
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
                    "observed_yield": [7.5, 8.5],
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
                {
                    "location_index": ["56003"],
                    "planting_date": [120],
                    "harvest_date": [280],
                }
            ).to_csv(input_root / "crop_calendar.csv", index=False)
            pd.DataFrame(
                {
                    "location_index": ["56003"],
                    "irrigation_method": [4],
                }
            ).to_csv(management_root / "irrigation_methods.csv", index=False)

            paths = AquaCropInputPaths.from_input_root(input_root)
            crop_para = load_crop_parameters(paths)
            specs = load_calibration_specs(
                calibration_root / "AquaCrop_Par_list.csv",
                crop_para=crop_para,
                default_range_fraction=0.3,
            )
            locations = load_calibration_locations(calibration_root / "calibration_locations.csv")
            observed = load_observed_yield(calibration_root / "observed_yield.csv")
            jobs = build_simulation_jobs(
                locations,
                soil_csv=paths.soil_input_csv,
                crop_calendar_csv=paths.crop_calendar_csv,
                irrigation_method_csv=management_root / "irrigation_methods.csv",
                fert_or_not=False,
            )
            calibrated_crop_para = parameter_vector_to_calibrated_crop_para([0.8], specs, crop_para)

            def fake_aquacrop_simulation(**kwargs):
                self.assertEqual(kwargs["location_index"], "56003")
                self.assertEqual(kwargs["irrigation_method"], 4)
                self.assertEqual(kwargs["planting_date"], 120)
                self.assertEqual(kwargs["harvest_date"], 280)
                self.assertFalse(kwargs["Fert_or_not"])
                self.assertEqual(kwargs["crop_para"][48], 0.8)
                return np.array([1.0, 7.5, 8.5])

            simulated = run_parameter_set(
                jobs,
                crop_para=calibrated_crop_para,
                input_paths=paths,
                simulation_function=fake_aquacrop_simulation,
                drop_first_simulation_year=True,
            )
            objective, diagnostics = location_mean_nrmse(observed, simulated)

            self.assertEqual(simulated["year"].tolist(), [2001, 2002])
            self.assertEqual(simulated["simulated_yield"].tolist(), [7.5, 8.5])
            self.assertEqual(objective, 0.0)
            self.assertEqual(diagnostics["location_index"].tolist(), ["56003"])


if __name__ == "__main__":
    unittest.main()
