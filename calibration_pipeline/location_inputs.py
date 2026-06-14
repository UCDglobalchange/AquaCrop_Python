"""Calibration location input handling."""

import pandas as pd

from aquacrop_pipeline.simulation_inputs import get_location_crop_calendar
from aquacrop_pipeline.simulation_inputs import get_location_fertility_rate
from aquacrop_pipeline.simulation_inputs import get_location_irrigation_method
from aquacrop_pipeline.simulation_inputs import get_location_soil_inputs


REQUIRED_LOCATION_COLUMNS = {"location_index", "start_year", "end_year"}


def load_calibration_locations(calibration_locations_csv):
    """Load calibration locations and optional per-location crop calendar dates."""
    locations = pd.read_csv(calibration_locations_csv, dtype={"location_index": str})
    missing_columns = REQUIRED_LOCATION_COLUMNS.difference(locations.columns)
    if missing_columns:
        raise ValueError(f"Calibration locations input is missing columns: {sorted(missing_columns)}")

    locations = locations.copy()
    locations["location_index"] = locations["location_index"].astype(str)
    locations["start_year"] = pd.to_numeric(locations["start_year"], errors="raise").astype(int)
    locations["end_year"] = pd.to_numeric(locations["end_year"], errors="raise").astype(int)

    invalid_window = locations["end_year"] < locations["start_year"]
    if invalid_window.any():
        bad_locations = locations.loc[invalid_window, "location_index"].tolist()
        raise ValueError(f"Calibration locations have end_year before start_year: {bad_locations}")
    if locations["location_index"].duplicated().any():
        raise ValueError("Calibration locations input has duplicate location_index rows")
    return locations


def build_simulation_jobs(
    calibration_locations,
    *,
    soil_csv,
    crop_calendar_csv,
    irrigation_method_csv,
    fert_or_not,
    configured_irrigation_method=None,
    fertility_rate=None,
    fert_rates=None,
):
    """Build per-location AquaCrop simulation job dictionaries for calibration."""
    jobs = []
    for _, row in calibration_locations.iterrows():
        location_index = str(row["location_index"])
        planting_date, harvest_date = get_location_crop_calendar(
            location_index,
            crop_calendar_csv=crop_calendar_csv,
        )
        soil_inputs = get_location_soil_inputs(location_index, soil_csv=soil_csv)
        irrigation_method = get_location_irrigation_method(
            location_index,
            irrigation_method_csv=irrigation_method_csv,
            irrigation_method=configured_irrigation_method,
        )
        if fert_or_not:
            fert_rate = get_location_fertility_rate(
                location_index,
                explicit_rate=fertility_rate,
                fert_rates=fert_rates,
            )
        else:
            fert_rate = None

        jobs.append(
            {
                "location_index": location_index,
                "irrigation_method": irrigation_method,
                "start_year": int(row["start_year"]),
                "end_year": int(row["end_year"]),
                "planting_date": int(planting_date),
                "harvest_date": int(harvest_date),
                "sand_perc": soil_inputs["sand_perc"],
                "clay_perc": soil_inputs["clay_perc"],
                "silt_perc": soil_inputs["silt_perc"],
                "soil_depth_bounds": soil_inputs["soil_depth_bounds"],
                "Fert_rate": fert_rate,
                "Fert_or_not": bool(fert_or_not),
            }
        )
    return jobs
