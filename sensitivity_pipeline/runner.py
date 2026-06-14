"""Run AquaCrop simulations for Sobol sensitivity-analysis parameter samples."""

import pickle
from pathlib import Path

import numpy as np

from aquacrop_pipeline import run_aquacrop_simulation
from calibration_pipeline.runner import parameter_vector_to_calibrated_crop_para
from .failure_logging import append_sensitivity_failure_log


def run_sensitivity_sample(
    parameter_vector,
    parameter_specs,
    simulation_jobs,
    *,
    crop_para,
    input_paths,
    input_config=None,
    simulation_function=run_aquacrop_simulation,
    drop_first_simulation_year=True,
    climate_start_year=None,
    co2_file_name=None,
):
    """Run one sensitivity parameter vector across all configured locations."""
    calibrated_crop_para = parameter_vector_to_calibrated_crop_para(parameter_vector, parameter_specs, crop_para)
    outputs = []
    for job in simulation_jobs:
        yearly_yield = simulation_function(
            location_index=job.get("location_index"),
            irrigation_method=job.get("irrigation_method"),
            start_year=job.get("start_year"),
            end_year=job.get("end_year"),
            planting_date=job.get("planting_date"),
            harvest_date=job.get("harvest_date"),
            sand_perc=job.get("sand_perc"),
            clay_perc=job.get("clay_perc"),
            silt_perc=job.get("silt_perc"),
            soil_depth_bounds=job.get("soil_depth_bounds"),
            Fert_rate=job.get("Fert_rate"),
            Fert_or_not=job.get("Fert_or_not", True),
            input_config=input_config,
            input_paths=input_paths,
            crop_para=calibrated_crop_para,
            parameter_mode="default",
            customized_parameters=None,
            climate_start_year=climate_start_year,
            co2_file_name=co2_file_name,
        )
        yearly_yield = np.asarray(yearly_yield, dtype=float).ravel()
        if drop_first_simulation_year:
            yearly_yield = yearly_yield[1:]
        outputs.extend(yearly_yield.tolist())
    return np.asarray(outputs, dtype=float)


def evaluate_parameter_sample_chunk(
    parameter_samples,
    *,
    sample_ids,
    parameter_specs,
    simulation_jobs,
    crop_para,
    input_paths,
    output_npz,
    partial_pickle,
    failure_jsonl,
    save_every=10,
    drop_first_simulation_year=True,
    climate_start_year=None,
    co2_file_name=None,
    input_config=None,
    simulation_function=run_aquacrop_simulation,
):
    """Evaluate one Slurm-array chunk of Sobol parameter samples."""
    parameter_samples = np.asarray(parameter_samples, dtype=float)
    sample_ids = np.asarray(sample_ids, dtype=int)
    output_npz = Path(output_npz)
    partial_pickle = Path(partial_pickle)
    failure_jsonl = Path(failure_jsonl)
    output_npz.parent.mkdir(parents=True, exist_ok=True)
    partial_pickle.parent.mkdir(parents=True, exist_ok=True)
    if save_every <= 0:
        raise ValueError("save_every must be positive")

    if partial_pickle.exists():
        with partial_pickle.open("rb") as file:
            state = pickle.load(file)
        done_ids = set(int(value) for value in state["done_ids"])
        y_map = {int(key): value for key, value in state["Y_map"].items()}
        n_out_ref = state["n_out_ref"]
    else:
        done_ids = set()
        y_map = {}
        n_out_ref = None

    newly_finished = 0
    for sample_id in sample_ids:
        sample_id = int(sample_id)
        if sample_id in done_ids:
            continue
        try:
            y_arr = run_sensitivity_sample(
                parameter_samples[sample_id, :],
                parameter_specs,
                simulation_jobs,
                crop_para=crop_para,
                input_paths=input_paths,
                input_config=input_config,
                simulation_function=simulation_function,
                drop_first_simulation_year=drop_first_simulation_year,
                climate_start_year=climate_start_year,
                co2_file_name=co2_file_name,
            )
            if n_out_ref is None:
                n_out_ref = int(y_arr.size)
            if int(y_arr.size) != int(n_out_ref):
                raise ValueError(f"Output length changed at sample {sample_id}: {y_arr.size} vs {n_out_ref}")
            y_map[sample_id] = y_arr
        except Exception as error:
            y_map[sample_id] = None
            append_sensitivity_failure_log(
                failure_jsonl,
                sample_id=sample_id,
                parameter_vector=parameter_samples[sample_id, :],
                error=error,
            )

        done_ids.add(sample_id)
        newly_finished += 1
        if newly_finished % int(save_every) == 0:
            _write_partial(partial_pickle, done_ids, y_map, n_out_ref)

    _write_partial(partial_pickle, done_ids, y_map, n_out_ref)
    if n_out_ref is None:
        y_matrix = np.empty((len(sample_ids), 0), dtype=float)
    else:
        rows = []
        for sample_id in sample_ids:
            row = y_map.get(int(sample_id))
            if row is None:
                rows.append(np.full(int(n_out_ref), np.nan))
            else:
                rows.append(np.asarray(row, dtype=float))
        y_matrix = np.vstack(rows)

    np.savez_compressed(output_npz, sample_id=sample_ids, yield_=y_matrix)
    if partial_pickle.exists():
        partial_pickle.unlink()
    return {
        "output_npz": output_npz,
        "completed_samples": len(sample_ids),
        "n_outputs": 0 if n_out_ref is None else int(n_out_ref),
    }


def _write_partial(path, done_ids, y_map, n_out_ref):
    with Path(path).open("wb") as file:
        pickle.dump(
            {
                "done_ids": set(done_ids),
                "Y_map": dict(y_map),
                "n_out_ref": n_out_ref,
            },
            file,
        )
