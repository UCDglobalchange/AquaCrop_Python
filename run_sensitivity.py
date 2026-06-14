"""Generate and evaluate Sobol sensitivity-analysis samples."""

import argparse
import importlib.util
import math
import os
from pathlib import Path

import numpy as np

from aquacrop_pipeline.inputs import AquaCropInputPaths
from aquacrop_pipeline.inputs import load_crop_parameters
from aquacrop_pipeline.inputs import load_fertility_rates
from calibration_pipeline import build_simulation_jobs
from calibration_pipeline import load_calibration_locations
from calibration_pipeline import load_calibration_specs
from sensitivity_pipeline import SensitivityConfig
from sensitivity_pipeline import analyze_sobol_indices
from sensitivity_pipeline import build_sobol_problem
from sensitivity_pipeline import ensure_complete_trial_outputs
from sensitivity_pipeline import evaluate_parameter_sample_chunk
from sensitivity_pipeline import generate_sobol_parameter_samples
from sensitivity_pipeline import get_chunk_bounds
from sensitivity_pipeline import merge_chunk_outputs
from sensitivity_pipeline import sobol_chunk_size
from sensitivity_pipeline.samples import load_parameter_samples
from sensitivity_pipeline.samples import save_parameter_samples


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "aquacrop_sensitivity_config.py"
DEFAULT_AQUACROP_CONFIG_PATH = PROJECT_ROOT / "config" / "aquacrop_input_config.py"


def _parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=None, help="Optional sensitivity config path.")
    parser.add_argument("--sa-job-name", default=None, help="Override SA_Job_Name from the config.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate = subparsers.add_parser("generate", help="Generate Sobol parameter samples.")
    generate.add_argument("--base-sample-size", type=int, default=None)

    evaluate = subparsers.add_parser("evaluate", help="Evaluate one Slurm-array sample chunk.")
    evaluate.add_argument("--trial-id", type=int, default=None, help="One-based Slurm array task id.")
    evaluate.add_argument("--chunk-size", type=int, default=None, help="Override derived Sobol chunk size.")

    subparsers.add_parser("merge", help="Merge trial-level sensitivity outputs.")
    analyze = subparsers.add_parser("analyze", help="Merge outputs if needed and calculate Sobol S1/ST indices.")
    analyze.add_argument("--chunk-size", type=int, default=None, help="Override derived Sobol chunk size.")
    return parser.parse_args()


def _load_config_module(config_path, module_name):
    spec = importlib.util.spec_from_file_location(module_name, config_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load config from {config_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_user_config(config_path=None):
    """Load user-editable sensitivity config."""
    config_path = Path(config_path or os.environ.get("AQUACROP_SENSITIVITY_CONFIG", DEFAULT_CONFIG_PATH))
    return _load_config_module(config_path, "aquacrop_sensitivity_config")


def load_aquacrop_config():
    """Load the shared AquaCrop-only simulation config."""
    config_path = Path(os.environ.get("AQUACROP_INPUT_CONFIG", DEFAULT_AQUACROP_CONFIG_PATH))
    return _load_config_module(config_path, "aquacrop_input_config")


def _config_value(user_config, name, default=None):
    return getattr(user_config, name, default)


def _build_config(args, user_config, aquacrop_config):
    input_root = Path(getattr(aquacrop_config, "INPUT_ROOT", PROJECT_ROOT / "INPUT"))
    output_root = Path(getattr(aquacrop_config, "OUTPUT_ROOT", PROJECT_ROOT / "OUTPUT"))
    sa_job_name = (
        args.sa_job_name
        or _config_value(user_config, "SA_Job_Name", "Sobol_1")
    )
    return SensitivityConfig(input_root=input_root, output_root=output_root, sa_job_name=sa_job_name)


def _load_specs_and_crop_para(user_config, aquacrop_config, config):
    paths = getattr(aquacrop_config, "INPUT_PATHS", AquaCropInputPaths.from_input_root(config.input_root))
    crop_para = load_crop_parameters(
        paths,
        crop_file_name=getattr(aquacrop_config, "CROP_FILE_NAME", "MaizeGDD.CRO"),
    )
    parameter_csv = Path(_config_value(user_config, "SA_PARAMETER_CSV", config.parameter_csv))
    specs = load_calibration_specs(
        parameter_csv,
        crop_para=crop_para,
        default_range_fraction=float(_config_value(user_config, "DEFAULT_RANGE_FRACTION", 0.3)),
    )
    return paths, crop_para, specs


def _resolved_chunk_size(user_config, specs, explicit_chunk_size=None):
    if explicit_chunk_size is not None:
        return int(explicit_chunk_size)
    return sobol_chunk_size(
        len(specs),
        chunk_multiplier=int(_config_value(user_config, "SA_CHUNK_MULTIPLIER", 5)),
        calc_second_order=bool(_config_value(user_config, "SOBOL_CALC_SECOND_ORDER", True)),
    )


def _build_simulation_jobs(user_config, aquacrop_config, config, paths):
    locations_csv = Path(_config_value(user_config, "SA_LOCATIONS_CSV", config.locations_csv))
    sensitivity_locations = load_calibration_locations(locations_csv)
    management = getattr(aquacrop_config, "MANAGEMENT_CONFIG", {})
    fert_or_not = bool(management.get("fert_or_not", True))
    fertility_rate = management.get("fertility_rate", None)
    fert_rates = load_fertility_rates(paths) if fert_or_not and fertility_rate is None else None
    return build_simulation_jobs(
        sensitivity_locations,
        soil_csv=paths.soil_input_csv,
        crop_calendar_csv=paths.crop_calendar_csv,
        irrigation_method_csv=Path(
            getattr(aquacrop_config, "IRRIGATION_METHOD_CSV", config.input_root / "management" / "irrigation_methods.csv")
        ),
        fert_or_not=fert_or_not,
        configured_irrigation_method=management.get("irrigation_method", None),
        fertility_rate=fertility_rate,
        fert_rates=fert_rates,
    )


def generate_samples(args, user_config, aquacrop_config, config):
    paths, crop_para, specs = _load_specs_and_crop_para(user_config, aquacrop_config, config)
    del paths, crop_para
    problem = build_sobol_problem(specs)
    base_sample_size = args.base_sample_size or int(_config_value(user_config, "SOBOL_BASE_SAMPLE_SIZE", 2048))
    calc_second_order = bool(_config_value(user_config, "SOBOL_CALC_SECOND_ORDER", True))
    samples = generate_sobol_parameter_samples(
        problem,
        base_sample_size=base_sample_size,
        calc_second_order=calc_second_order,
    )
    save_parameter_samples(samples, config.sample_npy)
    chunk_size = _resolved_chunk_size(user_config, specs)
    array_count = int(math.ceil(samples.shape[0] / chunk_size)) if chunk_size > 0 else 0
    print("Sensitivity sample generation OK")
    print(f"sa_job_name: {config.sa_job_name}")
    print(f"parameters: {len(specs)}")
    print(f"base_sample_size: {base_sample_size}")
    print(f"total_samples: {samples.shape[0]}")
    print(f"sample_file: {config.sample_npy}")
    print(f"chunk_size: {chunk_size}")
    print(f"suggested_slurm_array: 1-{array_count}")


def evaluate_chunk(args, user_config, aquacrop_config, config):
    trial_id = args.trial_id
    if trial_id is None:
        trial_id = os.environ.get("SLURM_ARRAY_TASK_ID")
    if trial_id is None:
        raise ValueError("trial id is required; pass --trial-id or run under a Slurm array")
    trial_id = int(trial_id)

    paths, crop_para, specs = _load_specs_and_crop_para(user_config, aquacrop_config, config)
    parameter_samples = load_parameter_samples(config.sample_npy)
    chunk_size = _resolved_chunk_size(user_config, specs, explicit_chunk_size=args.chunk_size)
    start, end = get_chunk_bounds(parameter_samples.shape[0], trial_id, chunk_size)
    sample_ids = np.arange(start, end, dtype=int)
    simulation_jobs = _build_simulation_jobs(user_config, aquacrop_config, config, paths)
    config.sensitivity_output_root.mkdir(parents=True, exist_ok=True)
    if len(sample_ids) == 0:
        print(f"Trial {trial_id} has no samples to evaluate")
        return

    result = evaluate_parameter_sample_chunk(
        parameter_samples,
        sample_ids=sample_ids,
        parameter_specs=specs,
        simulation_jobs=simulation_jobs,
        crop_para=crop_para,
        input_paths=paths,
        output_npz=config.trial_output_npz(trial_id),
        partial_pickle=config.trial_partial_pickle(trial_id),
        failure_jsonl=config.trial_failure_jsonl(trial_id),
        save_every=int(_config_value(user_config, "SAVE_EVERY", 10)),
        drop_first_simulation_year=bool(_config_value(user_config, "DROP_FIRST_SIMULATION_YEAR", True)),
        input_config=aquacrop_config,
    )
    print("Sensitivity chunk evaluation OK")
    print(f"sa_job_name: {config.sa_job_name}")
    print(f"trial_id: {trial_id}")
    print(f"sample_range: {start}-{end}")
    print(f"completed_samples: {result['completed_samples']}")
    print(f"output_npz: {result['output_npz']}")


def merge_outputs(args, user_config, config):
    del args, user_config
    output = merge_chunk_outputs(config.sensitivity_output_root, sa_job_name=config.sa_job_name)
    print("Sensitivity output merge OK")
    print(f"npz: {output['npz']}")
    print(f"csv: {output['csv']}")


def analyze_outputs(args, user_config, aquacrop_config, config):
    paths, crop_para, specs = _load_specs_and_crop_para(user_config, aquacrop_config, config)
    del paths, crop_para
    problem = build_sobol_problem(specs)
    parameter_samples = load_parameter_samples(config.sample_npy)
    chunk_size = _resolved_chunk_size(user_config, specs, explicit_chunk_size=args.chunk_size)
    ensure_complete_trial_outputs(
        config.sensitivity_output_root,
        sa_job_name=config.sa_job_name,
        total_samples=parameter_samples.shape[0],
        chunk_size=chunk_size,
    )
    if config.all_outputs_npz.exists():
        merged_output = {"npz": config.all_outputs_npz, "csv": config.all_outputs_csv}
        print(f"Using existing merged output: {config.all_outputs_npz}")
    else:
        merged_output = merge_chunk_outputs(config.sensitivity_output_root, sa_job_name=config.sa_job_name)
        print(f"Merged trial outputs: {merged_output['npz']}")

    analysis_output = analyze_sobol_indices(
        merged_output["npz"],
        problem,
        output_dir=config.sensitivity_output_root,
        sa_job_name=config.sa_job_name,
        calc_second_order=bool(_config_value(user_config, "SOBOL_CALC_SECOND_ORDER", True)),
    )
    print("Sensitivity Sobol analysis OK")
    print(f"indices_csv: {analysis_output['csv']}")
    print(f"indices_plot: {analysis_output['plot']}")


def main():
    args = _parse_args()
    user_config = load_user_config(args.config)
    aquacrop_config = load_aquacrop_config()
    config = _build_config(args, user_config, aquacrop_config)
    if args.command == "generate":
        generate_samples(args, user_config, aquacrop_config, config)
    elif args.command == "evaluate":
        evaluate_chunk(args, user_config, aquacrop_config, config)
    elif args.command == "merge":
        merge_outputs(args, user_config, config)
    elif args.command == "analyze":
        analyze_outputs(args, user_config, aquacrop_config, config)
    else:
        raise ValueError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
