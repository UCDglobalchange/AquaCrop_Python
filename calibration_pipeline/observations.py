"""Observed yield input handling for calibration."""

import pandas as pd


OBSERVED_YIELD_COLUMNS = {"location_index", "year", "observed_yield"}


def load_observed_yield(observed_yield_csv):
    """Load observed yield in normalized calibration format."""
    observed = pd.read_csv(observed_yield_csv, dtype={"location_index": str})
    missing_columns = OBSERVED_YIELD_COLUMNS.difference(observed.columns)
    if missing_columns:
        raise ValueError(f"Observed yield input is missing columns: {sorted(missing_columns)}")

    observed = observed[["location_index", "year", "observed_yield"]].copy()
    observed["location_index"] = observed["location_index"].astype(str)
    observed["year"] = pd.to_numeric(observed["year"], errors="raise").astype(int)
    observed["observed_yield"] = pd.to_numeric(observed["observed_yield"], errors="raise").astype(float)
    observed = observed.sort_values(["location_index", "year"]).reset_index(drop=True)
    if observed.duplicated(["location_index", "year"]).any():
        raise ValueError("Observed yield input has duplicate location_index/year rows")
    return observed
