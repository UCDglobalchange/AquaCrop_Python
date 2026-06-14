"""Run AquaCrop simulations for calibration parameter sets."""

import pandas as pd
import numpy as np

from aquacrop_pipeline import run_aquacrop_simulation


def parameter_vector_to_calibrated_crop_para(parameter_vector, calibration_specs, crop_para):
    """Return a crop_para copy updated from an ordered calibration vector."""
    values = [float(value) for value in parameter_vector]
    if len(values) != len(calibration_specs):
        raise ValueError(f"parameter vector length {len(values)} != expected {len(calibration_specs)}")
    calibrated_crop_para = np.array(crop_para, dtype=float, copy=True)
    for index, value in enumerate(values):
        crop_para_index = int(calibration_specs[index]["crop_para_index"])
        if crop_para_index < 0 or crop_para_index >= len(calibrated_crop_para):
            raise ValueError(
                f"crop_para_index {crop_para_index} for {calibration_specs[index]['par']!r} "
                f"is outside crop_para length {len(calibrated_crop_para)}"
            )
        calibrated_crop_para[crop_para_index] = value
    return calibrated_crop_para


def run_parameter_set(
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
    """Run one customized parameter set for all calibration jobs."""
    rows = []
    for job in simulation_jobs:
        yearly_yield = simulation_function(
            location_index=job["location_index"],
            irrigation_method=job["irrigation_method"],
            start_year=job["start_year"],
            end_year=job["end_year"],
            planting_date=job["planting_date"],
            harvest_date=job["harvest_date"],
            sand_perc=job["sand_perc"],
            clay_perc=job["clay_perc"],
            silt_perc=job["silt_perc"],
            soil_depth_bounds=job.get("soil_depth_bounds"),
            Fert_rate=job.get("Fert_rate"),
            Fert_or_not=job.get("Fert_or_not", True),
            input_config=input_config,
            input_paths=input_paths,
            crop_para=crop_para,
            parameter_mode="default",
            customized_parameters=None,
            climate_start_year=climate_start_year,
            co2_file_name=co2_file_name,
        )
        years = list(range(int(job["start_year"]), int(job["end_year"]) + 1))
        if len(yearly_yield) != len(years):
            raise ValueError(
                f"Simulation output length {len(yearly_yield)} does not match "
                f"year window {job['start_year']}-{job['end_year']} for location_index={job['location_index']}"
            )
        if drop_first_simulation_year:
            years = years[1:]
            yearly_yield = yearly_yield[1:]
        for year, simulated_yield in zip(years, yearly_yield):
            rows.append(
                {
                    "location_index": str(job["location_index"]),
                    "year": int(year),
                    "simulated_yield": float(simulated_yield),
                }
            )
    return pd.DataFrame(rows, columns=["location_index", "year", "simulated_yield"])
