import tempfile
import unittest
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

from calibration_pipeline.location_inputs import load_calibration_locations
from calibration_pipeline.location_inputs import build_simulation_jobs
from calibration_pipeline.objective import location_mean_nrmse
from calibration_pipeline.objective import global_rmse
from calibration_pipeline.objective import objective_value
from calibration_pipeline.observations import load_observed_yield
from calibration_pipeline.outputs import create_calibration_plots
from calibration_pipeline.parameter_space import load_calibration_specs
from calibration_pipeline.runner import parameter_vector_to_calibrated_crop_para
from calibration_pipeline.runner import run_parameter_set
from calibration_pipeline.spotpy_setup import SpotPyAquaCropSetup


class CalibrationPipelineTest(unittest.TestCase):
    def test_loads_observed_yield_in_standard_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            observed_csv = Path(tmp) / "observed_yield.csv"
            pd.DataFrame(
                {
                    "location_index": [56003, 56003],
                    "year": [2001, 2002],
                    "observed_yield": [7.8, 8.1],
                }
            ).to_csv(observed_csv, index=False)

            observed = load_observed_yield(observed_csv)

            self.assertEqual(observed["location_index"].tolist(), ["56003", "56003"])
            self.assertEqual(observed["year"].tolist(), [2001, 2002])
            self.assertEqual(observed["observed_yield"].tolist(), [7.8, 8.1])

    def test_load_observed_yield_requires_standard_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            observed_csv = Path(tmp) / "observed_yield.csv"
            pd.DataFrame({"location_index": ["56003"], "yield": [7.8]}).to_csv(observed_csv, index=False)

            with self.assertRaisesRegex(ValueError, "observed_yield"):
                load_observed_yield(observed_csv)

    def test_loads_calibration_locations_with_year_window_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            locations_csv = Path(tmp) / "calibration_locations.csv"
            pd.DataFrame(
                {
                    "location_index": ["56003", "17075"],
                    "start_year": [2000, 2001],
                    "end_year": [2024, 2023],
                }
            ).to_csv(locations_csv, index=False)

            locations = load_calibration_locations(locations_csv)

            self.assertEqual(locations["location_index"].tolist(), ["56003", "17075"])
            self.assertEqual(locations["start_year"].tolist(), [2000, 2001])
            self.assertEqual(locations["end_year"].tolist(), [2024, 2023])
            self.assertNotIn("planting_date", locations.columns)
            self.assertNotIn("harvest_date", locations.columns)

    def test_builds_simulation_jobs_from_shared_aquacrop_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            locations_csv = tmp_path / "calibration_locations.csv"
            soil_csv = tmp_path / "soil_inputs.csv"
            crop_calendar_csv = tmp_path / "crop_calendar.csv"
            irrigation_method_csv = tmp_path / "irrigation_methods.csv"
            pd.DataFrame(
                {
                    "location_index": ["56003", "17075"],
                    "start_year": [2000, 2001],
                    "end_year": [2002, 2003],
                }
            ).to_csv(locations_csv, index=False)
            pd.DataFrame(
                {
                    "location_index": ["56003", "17075"],
                    "planting_date": [120, 130],
                    "harvest_date": [280, 290],
                }
            ).to_csv(crop_calendar_csv, index=False)
            pd.DataFrame(
                {
                    "location_index": ["56003", "56003", "17075"],
                    "depth": [10, 30, 10],
                    "sand": [54.2, 52.0, 40.0],
                    "silt": [28.6, 28.2, 40.0],
                    "clay": [14.4, 16.0, 20.0],
                }
            ).to_csv(soil_csv, index=False)
            fert_rates = pd.DataFrame(
                {
                    "Region_name": ["Wyoming", "Illinois"],
                    "Total_Fert": [110.0, 180.0],
                }
            )
            pd.DataFrame(
                {"location_index": ["56003", "17075"], "irrigation_method": [4, 0]}
            ).to_csv(irrigation_method_csv, index=False)

            locations = load_calibration_locations(locations_csv)
            jobs = build_simulation_jobs(
                locations,
                soil_csv=soil_csv,
                crop_calendar_csv=crop_calendar_csv,
                irrigation_method_csv=irrigation_method_csv,
                fert_or_not=True,
                fertility_rate=None,
                fert_rates=fert_rates,
            )

            self.assertEqual(len(jobs), 2)
            self.assertEqual(jobs[0]["location_index"], "56003")
            self.assertEqual((jobs[0]["planting_date"], jobs[0]["harvest_date"]), (120, 280))
            self.assertEqual(jobs[0]["soil_depth_bounds"], [(0.0, 0.1), (0.1, 0.3)])
            self.assertEqual(jobs[0]["Fert_rate"], 110.0)
            self.assertEqual((jobs[1]["planting_date"], jobs[1]["harvest_date"]), (130, 290))
            self.assertEqual(jobs[1]["soil_depth_bounds"], [(0.0, 0.1)])
            self.assertEqual(jobs[1]["Fert_rate"], 180.0)

    def test_builds_simulation_jobs_without_fertility_input_when_disabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            locations = pd.DataFrame(
                {
                    "location_index": ["56003"],
                    "start_year": [2000],
                    "end_year": [2002],
                }
            )
            soil_csv = tmp_path / "soil_inputs.csv"
            crop_calendar_csv = tmp_path / "crop_calendar.csv"
            irrigation_method_csv = tmp_path / "irrigation_methods.csv"
            pd.DataFrame(
                {
                    "location_index": ["56003"],
                    "depth": [10],
                    "sand": [54.2],
                    "silt": [28.6],
                    "clay": [14.4],
                }
            ).to_csv(soil_csv, index=False)
            pd.DataFrame(
                {"location_index": ["56003"], "planting_date": [130], "harvest_date": [290]}
            ).to_csv(crop_calendar_csv, index=False)
            pd.DataFrame({"location_index": ["56003"], "irrigation_method": [4]}).to_csv(
                irrigation_method_csv, index=False
            )

            jobs = build_simulation_jobs(
                locations,
                soil_csv=soil_csv,
                crop_calendar_csv=crop_calendar_csv,
                irrigation_method_csv=irrigation_method_csv,
                fert_or_not=False,
            )

            self.assertFalse(jobs[0]["Fert_or_not"])
            self.assertIsNone(jobs[0]["Fert_rate"])

    def test_parameter_space_uses_listed_rows_crop_indices_and_ranges(self):
        table = pd.DataFrame(
            {
                "Par": ["GDDays_ToFlowering", "CCx", "CDC"],
                "crop_para_index": [71, 48, 74],
                "default": [800, 0.9, 0.01],
                "range": [0.25, "", 0.5],
                "lo_bound": [700, "", ""],
                "up_bound": [900, "", ""],
                "abs_lo_bound": ["", "", 0.001],
                "abs_up_bound": ["", "", 0.02],
            }
        )
        crop_para = np.zeros(80)
        crop_para[71] = 800
        crop_para[48] = 0.9
        crop_para[74] = 0.01

        specs = load_calibration_specs(table, crop_para=crop_para, default_range_fraction=0.3)

        self.assertEqual([spec["par"] for spec in specs], ["GDDays_ToFlowering", "CCx", "CDC"])
        self.assertEqual([spec["crop_para_index"] for spec in specs], [71, 48, 74])
        self.assertEqual(specs[0]["low"], 600.0)
        self.assertEqual(specs[0]["high"], 1000.0)
        self.assertAlmostEqual(specs[1]["low"], 0.63)
        self.assertAlmostEqual(specs[1]["high"], 1.17)
        self.assertAlmostEqual(specs[2]["low"], 0.005)
        self.assertAlmostEqual(specs[2]["high"], 0.015)

    def test_parameter_space_rejects_duplicate_crop_indices(self):
        table = pd.DataFrame(
            {
                "Par": ["CCx", "CCx_alias"],
                "crop_para_index": [48, 48],
                "default": [0.9, 0.9],
                "range": [0.3, 0.3],
            }
        )

        with self.assertRaisesRegex(ValueError, "duplicate crop_para_index"):
            load_calibration_specs(table, crop_para=np.zeros(80))

    def test_parameter_space_rejects_out_of_range_crop_indices(self):
        table = pd.DataFrame(
            {
                "Par": ["CCx"],
                "crop_para_index": [99],
                "default": [0.9],
                "range": [0.3],
            }
        )

        with self.assertRaisesRegex(ValueError, "crop_para_index"):
            load_calibration_specs(table, crop_para=np.zeros(80))

    def test_parameter_vector_updates_crop_para_copy_in_spec_order(self):
        specs = [{"par": "GDDays_ToSenescence", "crop_para_index": 69}, {"par": "CCx", "crop_para_index": 48}]
        crop_para = np.zeros(80)
        crop_para[69] = 1200.0
        crop_para[48] = 0.9

        calibrated = parameter_vector_to_calibrated_crop_para([900, 0.85], specs, crop_para)

        self.assertEqual(calibrated[69], 900.0)
        self.assertEqual(calibrated[48], 0.85)
        self.assertEqual(crop_para[69], 1200.0)
        self.assertEqual(crop_para[48], 0.9)

    def test_run_parameter_set_drops_first_year_when_configured(self):
        jobs = [
            {
                "location_index": "56003",
                "irrigation_method": 4,
                "start_year": 2000,
                "end_year": 2002,
                "planting_date": 120,
                "harvest_date": 280,
                "sand_perc": np.array([40.0]),
                "clay_perc": np.array([20.0]),
                "silt_perc": np.array([40.0]),
                "soil_depth_bounds": [(0.0, 1.0)],
                "Fert_rate": None,
                "Fert_or_not": False,
            }
        ]

        def fake_simulation(**kwargs):
            self.assertEqual(kwargs["parameter_mode"], "default")
            self.assertIsNone(kwargs["customized_parameters"])
            self.assertEqual(kwargs["crop_para"][48], 0.85)
            self.assertEqual(kwargs["climate_start_year"], 1981)
            self.assertEqual(kwargs["co2_file_name"], "Custom.CO2")
            return np.array([1.0, 2.0, 3.0])

        crop_para = np.zeros(80)
        crop_para[48] = 0.9
        calibrated_crop_para = crop_para.copy()
        calibrated_crop_para[48] = 0.85
        result = run_parameter_set(
            jobs,
            crop_para=calibrated_crop_para,
            input_paths=object(),
            simulation_function=fake_simulation,
            drop_first_simulation_year=True,
            climate_start_year=1981,
            co2_file_name="Custom.CO2",
        )

        self.assertEqual(result["location_index"].tolist(), ["56003", "56003"])
        self.assertEqual(result["year"].tolist(), [2001, 2002])
        self.assertEqual(result["simulated_yield"].tolist(), [2.0, 3.0])

    def test_location_mean_nrmse_averages_locations_equally(self):
        observed = pd.DataFrame(
            {
                "location_index": ["A", "A", "B", "B"],
                "year": [2001, 2002, 2001, 2002],
                "observed_yield": [10.0, 10.0, 20.0, 20.0],
            }
        )
        simulated = pd.DataFrame(
            {
                "location_index": ["A", "A", "B", "B"],
                "year": [2001, 2002, 2001, 2002],
                "simulated_yield": [9.0, 11.0, 18.0, 22.0],
            }
        )

        mean_nrmse, by_location = location_mean_nrmse(observed, simulated)

        self.assertAlmostEqual(mean_nrmse, 0.1)
        self.assertEqual(by_location["location_index"].tolist(), ["A", "B"])
        self.assertAlmostEqual(by_location.loc[0, "nrmse"], 0.1)
        self.assertAlmostEqual(by_location.loc[1, "nrmse"], 0.1)

    def test_global_rmse_builtin_objective(self):
        observed = pd.DataFrame(
            {
                "location_index": ["A", "A"],
                "year": [2001, 2002],
                "observed_yield": [10.0, 14.0],
            }
        )
        simulated = pd.DataFrame(
            {
                "location_index": ["A", "A"],
                "year": [2001, 2002],
                "simulated_yield": [8.0, 16.0],
            }
        )

        self.assertAlmostEqual(global_rmse(observed, simulated), 2.0)

    def test_objective_value_accepts_scalar_or_tuple_result(self):
        self.assertEqual(objective_value(0.25), 0.25)
        self.assertEqual(objective_value((0.5, pd.DataFrame({"x": [1]}))), 0.5)

    def test_spotpy_setup_uses_custom_objective_function(self):
        observed = pd.DataFrame(
            {
                "location_index": ["A", "A"],
                "year": [2001, 2002],
                "observed_yield": [10.0, 14.0],
            }
        )

        def custom_objective(obs, sim):
            return 42.0, pd.DataFrame({"diagnostic": [1]})

        setup = SpotPyAquaCropSetup(
            calibration_specs=[],
            simulation_jobs=[],
            observed_yield=observed,
            crop_para=np.zeros(80),
            input_paths=object(),
            objective_function=custom_objective,
        )

        self.assertEqual(setup.objectivefunction([8.0, 16.0], setup.evaluation()), 42.0)

    def test_spotpy_setup_logs_failures_and_returns_penalty(self):
        with tempfile.TemporaryDirectory() as tmp:
            failure_log = Path(tmp) / "failures.jsonl"
            observed = pd.DataFrame(
                {
                    "location_index": ["A", "A"],
                    "year": [2001, 2002],
                    "observed_yield": [10.0, 14.0],
                }
            )

            def failing_simulation(**_kwargs):
                raise RuntimeError("forced simulation failure")

            setup = SpotPyAquaCropSetup(
                calibration_specs=[{"par": "CCx", "crop_para_index": 48}],
                simulation_jobs=[
                    {
                        "location_index": "A",
                        "irrigation_method": 0,
                        "start_year": 2001,
                        "end_year": 2002,
                        "planting_date": 120,
                        "harvest_date": 280,
                        "sand_perc": np.array([40.0]),
                        "clay_perc": np.array([20.0]),
                        "silt_perc": np.array([40.0]),
                        "soil_depth_bounds": [(0.0, 1.0)],
                        "Fert_rate": None,
                        "Fert_or_not": False,
                    }
                ],
                observed_yield=observed,
                crop_para=np.zeros(80),
                input_paths=object(),
                penalty_value=999.0,
                simulation_function=failing_simulation,
                failure_log_path=failure_log,
            )

            result = setup.simulation([0.85])

            self.assertEqual(result, [999.0, 999.0])
            records = [json.loads(line) for line in failure_log.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["x"], [0.85])
            self.assertIn("forced simulation failure", records[0]["error"])
            self.assertIn("Traceback", records[0]["traceback"])

    def test_create_calibration_plots_from_spotpy_csv(self):
        if importlib.util.find_spec("matplotlib") is None:
            self.skipTest("matplotlib is not installed")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            results_csv = tmp_path / "SCEUA_AquaCrop.csv"
            pd.DataFrame(
                {
                    "like1": [0.4, 0.2, 0.3],
                    "parCCx": [0.8, 0.9, 0.85],
                    "sim0": [7.0, 7.8, 7.4],
                    "sim1": [8.0, 8.1, 8.3],
                }
            ).to_csv(results_csv, index=False)
            observed = pd.DataFrame(
                {
                    "location_index": ["56003", "56003"],
                    "year": [2001, 2002],
                    "observed_yield": [7.8, 8.1],
                }
            )

            outputs = create_calibration_plots(
                results_csv,
                observed,
                output_dir=tmp_path,
                output_prefix="SCEUA_AquaCrop",
            )

            self.assertTrue(outputs["objective_trace_png"].is_file())
            self.assertTrue(outputs["best_simulation_png"].is_file())
            self.assertEqual(outputs["best_objective"], 0.2)


if __name__ == "__main__":
    unittest.main()
