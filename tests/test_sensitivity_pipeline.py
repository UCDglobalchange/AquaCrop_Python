import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from aquacrop_pipeline.inputs import AquaCropInputPaths
from sensitivity_pipeline.analysis import analyze_sobol_indices
from sensitivity_pipeline.analysis import ensure_complete_trial_outputs
from sensitivity_pipeline.config import SensitivityConfig
from sensitivity_pipeline.outputs import merge_chunk_outputs
from sensitivity_pipeline.runner import evaluate_parameter_sample_chunk
from sensitivity_pipeline.samples import build_sobol_problem
from sensitivity_pipeline.samples import generate_sobol_parameter_samples
from sensitivity_pipeline.samples import get_chunk_bounds
from sensitivity_pipeline.samples import sobol_chunk_size
import run_sensitivity


class SensitivityPipelineTest(unittest.TestCase):
    def test_builds_sobol_problem_from_parameter_specs(self):
        specs = [
            {"par": "CCx", "low": 0.7, "high": 1.0},
            {"par": "CGC", "low": 0.001, "high": 0.02},
        ]

        problem = build_sobol_problem(specs)

        self.assertEqual(problem["num_vars"], 2)
        self.assertEqual(problem["names"], ["CCx", "CGC"])
        self.assertEqual(problem["bounds"], [[0.7, 1.0], [0.001, 0.02]])

    def test_generates_sobol_samples_with_injected_sampler(self):
        problem = {"num_vars": 2, "names": ["CCx", "CGC"], "bounds": [[0.7, 1.0], [0.001, 0.02]]}

        def fake_sampler(received_problem, base_sample_size, *, calc_second_order):
            self.assertEqual(received_problem, problem)
            self.assertEqual(base_sample_size, 4)
            self.assertFalse(calc_second_order)
            return np.array([[0.8, 0.01], [0.9, 0.02]])

        samples = generate_sobol_parameter_samples(
            problem,
            base_sample_size=4,
            calc_second_order=False,
            sampler=fake_sampler,
        )

        np.testing.assert_allclose(samples, np.array([[0.8, 0.01], [0.9, 0.02]]))

    def test_computes_sobol_chunk_size_and_bounds(self):
        self.assertEqual(sobol_chunk_size(num_parameters=41, chunk_multiplier=5), 420)
        self.assertEqual(sobol_chunk_size(num_parameters=41, chunk_multiplier=5, calc_second_order=False), 215)
        self.assertEqual(get_chunk_bounds(total_samples=1000, trial_id=1, chunk_size=420), (0, 420))
        self.assertEqual(get_chunk_bounds(total_samples=1000, trial_id=3, chunk_size=420), (840, 1000))
        self.assertEqual(get_chunk_bounds(total_samples=1000, trial_id=4, chunk_size=420), (1000, 1000))

    def test_sensitivity_config_builds_sa_job_name_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = SensitivityConfig(input_root=root / "INPUT", output_root=root / "OUTPUT", sa_job_name="demo")

            self.assertEqual(config.parameter_csv, root / "INPUT" / "sensitivity" / "AquaCrop_SA_Par_list.csv")
            self.assertEqual(config.locations_csv, root / "INPUT" / "sensitivity" / "sensitivity_locations.csv")
            self.assertEqual(config.sample_npy, root / "OUTPUT" / "sensitivity" / "SA_demo_Par_Sample.npy")
            self.assertEqual(
                config.trial_output_npz(2),
                root / "OUTPUT" / "sensitivity" / "SA_demo_trial_002_outputs.npz",
            )
            self.assertEqual(
                config.trial_partial_pickle(2),
                root / "OUTPUT" / "sensitivity" / "SA_demo_trial_002_partial.pkl",
            )
            self.assertEqual(
                config.trial_failure_jsonl(2),
                root / "OUTPUT" / "sensitivity" / "SA_demo_trial_002_errors.jsonl",
            )

    def test_old_sensitivity_job_field_is_not_used(self):
        class Args:
            sa_job_name = None

        UserConfig = type("UserConfig", (), {})
        setattr(UserConfig, "SA_" + "ID", "OldSA")
        AquaCropConfig = type("AquaCropConfig", (), {"INPUT_ROOT": Path("INPUT"), "OUTPUT_ROOT": Path("OUTPUT")})

        config = run_sensitivity._build_config(Args, UserConfig, AquaCropConfig)

        self.assertEqual(config.sa_job_name, "Sobol_1")

    def test_sensitivity_config_uses_aquacrop_input_and_output_roots(self):
        class Args:
            sa_job_name = None

        UserConfig = type("UserConfig", (), {"SA_Job_Name": "DemoSA"})
        AquaCropConfig = type(
            "AquaCropConfig",
            (),
            {
                "INPUT_ROOT": Path("/project/INPUT"),
                "OUTPUT_ROOT": Path("/project/OUTPUT"),
            },
        )

        config = run_sensitivity._build_config(Args, UserConfig, AquaCropConfig)

        self.assertEqual(config.input_root, Path("/project/INPUT"))
        self.assertEqual(config.output_root, Path("/project/OUTPUT"))
        self.assertEqual(config.sensitivity_output_root, Path("/project/OUTPUT/sensitivity"))

    def test_evaluates_sample_chunk_with_checkpoint_and_failure_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output_npz = root / "SA_demo_trial_001_outputs.npz"
            partial_pickle = root / "SA_demo_trial_001_partial.pkl"
            failure_jsonl = root / "SA_demo_trial_001_errors.jsonl"
            samples = np.array([[0.8], [0.9], [1.1]])
            specs = [{"par": "CCx", "crop_para_index": 1}]
            crop_para = np.array([10.0, 0.95])
            jobs = [{"location_index": "001", "start_year": 2000, "end_year": 2001}]
            paths = AquaCropInputPaths.from_input_root(root / "INPUT")

            def fake_simulation(**kwargs):
                ccx = float(kwargs["crop_para"][1])
                self.assertEqual(kwargs["climate_start_year"], 1981)
                self.assertEqual(kwargs["co2_file_name"], "Custom.CO2")
                if ccx > 1.0:
                    raise RuntimeError("sample failed")
                return np.array([ccx, ccx + 1.0])

            result = evaluate_parameter_sample_chunk(
                samples,
                sample_ids=[0, 1, 2],
                parameter_specs=specs,
                simulation_jobs=jobs,
                crop_para=crop_para,
                input_paths=paths,
                output_npz=output_npz,
                partial_pickle=partial_pickle,
                failure_jsonl=failure_jsonl,
                save_every=1,
                drop_first_simulation_year=False,
                simulation_function=fake_simulation,
                climate_start_year=1981,
                co2_file_name="Custom.CO2",
            )

            self.assertEqual(result["completed_samples"], 3)
            self.assertFalse(partial_pickle.exists())
            with np.load(output_npz) as saved:
                np.testing.assert_array_equal(saved["sample_id"], np.array([0, 1, 2]))
                np.testing.assert_allclose(saved["yield_"][0], np.array([0.8, 1.8]))
                np.testing.assert_allclose(saved["yield_"][1], np.array([0.9, 1.9]))
                self.assertTrue(np.isnan(saved["yield_"][2]).all())
            failure = json.loads(failure_jsonl.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(failure["sample_id"], 2)
            self.assertIn("sample failed", failure["error"])

    def test_merges_trial_outputs_in_sample_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            np.savez_compressed(
                root / "SA_demo_trial_002_outputs.npz",
                sample_id=np.array([2, 3]),
                yield_=np.array([[2.0], [3.0]]),
            )
            np.savez_compressed(
                root / "SA_demo_trial_001_outputs.npz",
                sample_id=np.array([0, 1]),
                yield_=np.array([[0.0], [1.0]]),
            )

            output = merge_chunk_outputs(root, sa_job_name="demo")

            self.assertEqual(output["npz"], root / "SA_demo_All_Outputs.npz")
            self.assertEqual(output["csv"], root / "SA_demo_All_Outputs.csv")
            with np.load(output["npz"]) as merged:
                np.testing.assert_array_equal(merged["sample_id"], np.array([0, 1, 2, 3]))
                np.testing.assert_allclose(merged["yield_"], np.array([[0.0], [1.0], [2.0], [3.0]]))
            csv = pd.read_csv(output["csv"])
            self.assertEqual(list(csv.columns), ["sample_id", "output_0"])
            self.assertEqual(csv["sample_id"].tolist(), [0, 1, 2, 3])

    def test_analysis_reports_missing_trial_sample_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            np.savez_compressed(
                root / "SA_demo_trial_001_outputs.npz",
                sample_id=np.array([0, 1]),
                yield_=np.array([[0.0], [1.0]]),
            )
            np.savez_compressed(
                root / "SA_demo_trial_002_outputs.npz",
                sample_id=np.array([3]),
                yield_=np.array([[3.0]]),
            )

            with self.assertRaisesRegex(ValueError, "trial 2.*sample_id 2"):
                ensure_complete_trial_outputs(
                    root,
                    sa_job_name="demo",
                    total_samples=4,
                    chunk_size=2,
                )

    def test_analysis_writes_sobol_indices_csv_and_plot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            merged_npz = root / "SA_demo_All_Outputs.npz"
            np.savez_compressed(
                merged_npz,
                sample_id=np.arange(6),
                yield_=np.array(
                    [
                        [1.0, 2.0],
                        [2.0, 3.0],
                        [3.0, 4.0],
                        [4.0, 5.0],
                        [5.0, 6.0],
                        [6.0, 7.0],
                    ]
                ),
            )
            problem = {"num_vars": 2, "names": ["CCx", "CGC"], "bounds": [[0.7, 1.0], [0.001, 0.02]]}

            def fake_analyzer(received_problem, y_scalar, *, calc_second_order, print_to_console):
                self.assertEqual(received_problem, problem)
                np.testing.assert_allclose(y_scalar, np.array([1.5, 2.5, 3.5, 4.5, 5.5, 6.5]))
                self.assertTrue(calc_second_order)
                self.assertFalse(print_to_console)
                return {
                    "S1": np.array([0.2, 0.4]),
                    "S1_conf": np.array([0.02, 0.04]),
                    "ST": np.array([0.5, 0.7]),
                    "ST_conf": np.array([0.05, 0.07]),
                }

            def fake_plotter(result, output_png):
                self.assertEqual(result["parameter"].tolist(), ["CCx", "CGC"])
                Path(output_png).write_text("plot", encoding="utf-8")
                return output_png

            output = analyze_sobol_indices(
                merged_npz,
                problem,
                output_dir=root,
                sa_job_name="demo",
                calc_second_order=True,
                analyzer=fake_analyzer,
                plotter=fake_plotter,
            )

            self.assertEqual(output["csv"], root / "SA_demo_Sobol_Indices.csv")
            self.assertEqual(output["plot"], root / "SA_demo_Sobol_S1_ST.png")
            result = pd.read_csv(output["csv"])
            self.assertEqual(list(result.columns), ["parameter", "S1", "S1_conf", "ST", "ST_conf"])
            self.assertEqual(result["parameter"].tolist(), ["CCx", "CGC"])
            np.testing.assert_allclose(result["S1"].to_numpy(), np.array([0.2, 0.4]))
            self.assertTrue(output["plot"].exists())


if __name__ == "__main__":
    unittest.main()
