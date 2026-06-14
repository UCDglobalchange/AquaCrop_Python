"""Helpers for preparing user-facing AquaCrop simulation inputs."""

import pandas as pd


STATE_CODE_TO_NAME = {
    "01": "Alabama",
    "04": "Arizona",
    "05": "Arkansas",
    "08": "Colorado",
    "17": "Illinois",
    "18": "Indiana",
    "19": "Iowa",
    "20": "Kansas",
    "21": "Kentucky",
    "27": "Minnesota",
    "31": "Nebraska",
    "37": "North Carolina",
    "38": "North Dakota",
    "42": "Pennsylvania",
    "48": "Texas",
    "55": "Wisconsin",
    "56": "Wyoming",
}


def get_location_metadata_row(location_metadata, location_index):
    """Return the metadata row for a location_index."""
    row = location_metadata[location_metadata["location_index"] == str(location_index)]
    if row.empty:
        raise ValueError(f"Missing location metadata for location_index={location_index}")
    return row.iloc[0]


def get_state_name(state_code):
    """Return state name from a two-digit state code."""
    return STATE_CODE_TO_NAME.get(str(state_code).zfill(2), str(state_code).zfill(2))


def get_location_fertility_rate(location_index, *, explicit_rate=None, fert_rates=None):
    """Return explicit fertilizer rate or look it up by state name."""
    if explicit_rate is not None:
        return explicit_rate
    if fert_rates is None:
        raise ValueError("fert_rates is required when explicit_rate is not provided")

    state_name = get_state_name(str(location_index)[:2])
    match = fert_rates[fert_rates["Region_name"] == state_name]
    if match.empty:
        raise ValueError(f"Missing fertility rate for state={state_name}")
    return float(match.Total_Fert.values[0])


def get_location_crop_calendar(location_index, *, crop_calendar_csv, planting_date=None, harvest_date=None):
    """Return planting and harvest DOY for a location.

    Explicit planting_date and harvest_date take priority. If either is missing,
    this function reads crop_calendar_csv, which must contain:
    location_index, planting_date, harvest_date.
    """
    if planting_date is not None and harvest_date is not None:
        return int(planting_date), int(harvest_date)

    crop_calendar = pd.read_csv(crop_calendar_csv, dtype={"location_index": str})
    required_columns = {"location_index", "planting_date", "harvest_date"}
    missing_columns = required_columns.difference(crop_calendar.columns)
    if missing_columns:
        raise ValueError(f"Crop calendar is missing columns: {sorted(missing_columns)}")

    row = crop_calendar[crop_calendar["location_index"] == str(location_index)]
    if row.empty:
        raise ValueError(f"Missing crop calendar row for location_index={location_index}")
    row = row.iloc[0]
    return int(row.planting_date), int(row.harvest_date)


def get_location_irrigation_method(location_index, *, irrigation_method_csv, irrigation_method=None):
    """Return explicit or location-specific AquaCrop irrigation method."""
    if irrigation_method is not None:
        return int(irrigation_method)

    methods = pd.read_csv(irrigation_method_csv, dtype={"location_index": str})
    required_columns = {"location_index", "irrigation_method"}
    missing_columns = required_columns.difference(methods.columns)
    if missing_columns:
        raise ValueError(f"Irrigation method input is missing columns: {sorted(missing_columns)}")

    row = methods[methods["location_index"] == str(location_index)]
    if row.empty:
        raise ValueError(f"Missing irrigation method row for location_index={location_index}")
    if len(row) > 1:
        raise ValueError(f"Duplicate irrigation method rows for location_index={location_index}")
    return int(pd.to_numeric(row.iloc[0].irrigation_method, errors="raise"))


def bottom_depths_to_bounds_meters(depth_values):
    """Convert soil layer bottom depths in cm to contiguous bounds in meters."""
    bottom_depths = [float(depth) for depth in depth_values]
    if any(depth <= 0 for depth in bottom_depths):
        raise ValueError("Soil depth values must be positive bottom depths in cm")
    if any(bottom_depths[i] <= bottom_depths[i - 1] for i in range(1, len(bottom_depths))):
        raise ValueError("Soil depth values must be strictly increasing bottom depths in cm")

    bounds = []
    top_cm = 0.0
    for bottom_cm in bottom_depths:
        bounds.append((top_cm / 100.0, bottom_cm / 100.0))
        top_cm = bottom_cm
    return bounds


def get_location_soil_inputs(location_index, *, soil_csv):
    """Return sand, clay, and silt arrays for a location.

    soil_csv must contain: location_index, depth, sand, clay, silt.
    Depth values are layer bottom depths in cm, for example 10, 30, 50, 60, 100.
    """
    soil = pd.read_csv(soil_csv, dtype={"location_index": str})
    required_columns = {"location_index", "depth", "sand", "clay", "silt"}
    missing_columns = required_columns.difference(soil.columns)
    if missing_columns:
        raise ValueError(f"Soil input is missing columns: {sorted(missing_columns)}")

    rows = soil[soil["location_index"] == str(location_index)].copy()
    if rows.empty:
        raise ValueError(f"Missing soil row for location_index={location_index}")
    rows["depth"] = pd.to_numeric(rows["depth"], errors="raise")

    result = {
        "sand_perc": rows["sand"].to_numpy(),
        "clay_perc": rows["clay"].to_numpy(),
        "silt_perc": rows["silt"].to_numpy(),
        "soil_depth_bounds": bottom_depths_to_bounds_meters(rows["depth"].to_numpy()),
    }
    return result
