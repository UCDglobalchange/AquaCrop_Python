"""Run AquaCrop calibration from the project root."""

import argparse
import importlib.util
import os
from pathlib import Path

from aquacrop_pipeline.inputs import AquaCropInputPaths
from aquacrop_pipeline.inputs import load_crop_parameters
from aquacrop_pipeline.inputs import load_fertility_rates
from calibration_pipeline import build_simulation_jobs
from calibration_pipeline import load_calibration_locations
from calibration_pipeline import load_calibration_specs
from calibration_pipeline import load_observed_yield
from calibration_pipeline.config import CalibrationConfig
from calibration_pipeline.outputs import create_calibration_plots
from calibration_pipeline.spotpy_setup import SpotPyAquaCropSetup
from calibration_pipeline.spotpy_setup import install_spotpy_uniform_parameters


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "aquacrop_calibration_config.py"
DEFAULT_AQUACROP_CONFIG_PATH = PROJECT_ROOT / "config" / "aquacrop_input_config.py"


def _parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--calibration-job-name", default=None)
    parser.add_argument("--dbformat", default=None)
    parser.add_argument("--parallel", default=None)
    parser.add_argument(
        "--repetitions",
        type=int,
        default=15000,
        help="Maximum number of SCE-UA parameter sets/model evaluations to run.",
    )
    parser.add_argument(
        "--ngs",
        type=int,
        default=50,
        help="Number of SCE-UA complexes used for global search.",
    )
    return parser.parse_args()


def _load_config_module(config_path, module_name):
    spec = importlib.util.spec_from_file_location(module_name, config_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load config from {config_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_user_config():
    """Load user-editable calibration config."""
    config_path = Path(os.environ.get("AQUACROP_CALIBRATION_CONFIG", DEFAULT_CONFIG_PATH))
    return _load_config_module(config_path, "aquacrop_calibration_config")


def load_aquacrop_config():
    """Load the shared AquaCrop-only simulation config."""
    config_path = Path(os.environ.get("AQUACROP_INPUT_CONFIG", DEFAULT_AQUACROP_CONFIG_PATH))
    return _load_config_module(config_path, "aquacrop_input_config")


def mpi_rank():
    """Return MPI rank when mpi4py is available, otherwise zero."""
    try:
        from mpi4py import MPI
    except Exception:
        return 0
    return MPI.COMM_WORLD.Get_rank()


def _config_value(user_config, name, default=None):
    return getattr(user_config, name, default)


def _calibration_job_name(user_config):
    """Return the user-facing calibration job name."""
    return _config_value(user_config, "Calibration_Job_Name", "SCEUA_AquaCrop")


def build_calibration_setup(args):
    """Build calibration components from input files and CLI settings."""
    user_config = load_user_config()
    aquacrop_config = load_aquacrop_config()
    input_root = Path(getattr(aquacrop_config, "INPUT_ROOT", PROJECT_ROOT / "INPUT"))
    output_root = Path(getattr(aquacrop_config, "OUTPUT_ROOT", PROJECT_ROOT / "OUTPUT")) / "calibration"
    paths = getattr(aquacrop_config, "INPUT_PATHS", AquaCropInputPaths.from_input_root(input_root))
    config = CalibrationConfig(
        input_root=input_root,
        output_root=output_root,
        drop_first_simulation_year=bool(_config_value(user_config, "DROP_FIRST_SIMULATION_YEAR", True)),
        default_range_fraction=float(_config_value(user_config, "DEFAULT_RANGE_FRACTION", 0.3)),
        calibration_job_name=args.calibration_job_name or _calibration_job_name(user_config),
        spotpy_dbformat=args.dbformat or _config_value(user_config, "SPOTPY_DBFORMAT", "csv"),
        spotpy_parallel=args.parallel or "seq",
        sceua_repetitions=args.repetitions,
        sceua_ngs=args.ngs,
        objective_function=_config_value(user_config, "OBJECTIVE_FUNCTION"),
    )

    crop_para = load_crop_parameters(
        paths,
        crop_file_name=getattr(aquacrop_config, "CROP_FILE_NAME", "MaizeGDD.CRO"),
    )
    calibration_specs = load_calibration_specs(
        config.calibration_root / "AquaCrop_Par_list.csv",
        crop_para=crop_para,
        default_range_fraction=config.default_range_fraction,
    )
    calibration_locations = load_calibration_locations(config.calibration_locations_csv)
    observed_yield = load_observed_yield(config.observed_yield_csv)

    management = getattr(aquacrop_config, "MANAGEMENT_CONFIG", {})
    fert_or_not = bool(management.get("fert_or_not", True))
    fertility_rate = management.get("fertility_rate", None)
    fert_rates = load_fertility_rates(paths) if fert_or_not and fertility_rate is None else None
    simulation_jobs = build_simulation_jobs(
        calibration_locations,
        soil_csv=paths.soil_input_csv,
        crop_calendar_csv=paths.crop_calendar_csv,
        irrigation_method_csv=getattr(aquacrop_config, "IRRIGATION_METHOD_CSV", input_root / "management" / "irrigation_methods.csv"),
        fert_or_not=fert_or_not,
        configured_irrigation_method=management.get("irrigation_method", None),
        fertility_rate=fertility_rate,
        fert_rates=fert_rates,
    )

    setup = SpotPyAquaCropSetup(
        calibration_specs=calibration_specs,
        simulation_jobs=simulation_jobs,
        observed_yield=observed_yield,
        crop_para=crop_para,
        input_paths=paths,
        input_config=aquacrop_config,
        drop_first_simulation_year=config.drop_first_simulation_year,
        objective_function=config.objective_function,
        failure_log_path=config.failure_log_jsonl,
    )
    return config, setup, calibration_specs, simulation_jobs, observed_yield


def run_spotpy_sceua(config, setup, observed_yield):
    """Install SpotPy parameters and run SCE-UA."""
    try:
        import spotpy
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError("spotpy is required to run calibration; use --dry-run to validate inputs") from exc

    install_spotpy_uniform_parameters(setup.__class__, setup.calibration_specs)
    config.output_root.mkdir(parents=True, exist_ok=True)
    dbname = str(config.output_root / config.calibration_job_name)
    sampler = spotpy.algorithms.sceua(
        setup,
        dbname=dbname,
        dbformat=config.spotpy_dbformat,
        parallel=config.spotpy_parallel,
    )
    sampler.sample(config.sceua_repetitions, ngs=config.sceua_ngs)
    if mpi_rank() == 0:
        results_csv = config.output_root / f"{config.calibration_job_name}.csv"
        plot_outputs = create_calibration_plots(
            results_csv,
            observed_yield,
            output_dir=config.output_root,
            output_prefix=config.calibration_job_name,
        )
        print(f"Objective trace plot: {plot_outputs['objective_trace_png']}")
        print(f"Best simulation plot: {plot_outputs['best_simulation_png']}")


def main():
    args = _parse_args()
    config, setup, calibration_specs, simulation_jobs, observed_yield = build_calibration_setup(args)
    if args.dry_run:
        print("Calibration dry run OK")
        print(f"parameters: {len(calibration_specs)}")
        print(f"locations: {len(simulation_jobs)}")
        print(f"observations: {len(observed_yield)}")
        print(f"calibration_job_name: {config.calibration_job_name}")
        print(f"calibration_output_dir: {config.output_root}")
        print(f"drop_first_simulation_year: {config.drop_first_simulation_year}")
        print(f"objective_function: {config.objective_function.__name__}")
        return

    run_spotpy_sceua(config, setup, observed_yield)


if __name__ == "__main__":
    main()
