"""Calibration objective functions."""

import numpy as np
import pandas as pd


def _merge_observed_simulated(observed, simulated):
    obs = observed[["location_index", "year", "observed_yield"]].copy()
    sim = simulated[["location_index", "year", "simulated_yield"]].copy()
    obs["location_index"] = obs["location_index"].astype(str)
    sim["location_index"] = sim["location_index"].astype(str)

    if obs.duplicated(["location_index", "year"]).any():
        raise ValueError("Observed yield has duplicate location_index/year rows")
    if sim.duplicated(["location_index", "year"]).any():
        raise ValueError("Simulated yield has duplicate location_index/year rows")

    merged = obs.merge(sim, on=["location_index", "year"], how="left", validate="one_to_one")
    if merged["simulated_yield"].isna().any():
        missing = merged.loc[merged["simulated_yield"].isna(), ["location_index", "year"]]
        raise ValueError(f"Missing simulated yield for observed rows: {missing.to_dict('records')}")
    return merged


def objective_value(objective_result):
    """Return the scalar objective value from a scalar or ``(value, diagnostics)`` result."""
    if isinstance(objective_result, tuple):
        objective_result = objective_result[0]
    return float(objective_result)


def global_rmse(observed, simulated):
    """Return RMSE over all matched location-year rows."""
    merged = _merge_observed_simulated(observed, simulated)
    obs_values = merged["observed_yield"].astype(float).to_numpy()
    sim_values = merged["simulated_yield"].astype(float).to_numpy()
    return float(np.sqrt(np.mean((sim_values - obs_values) ** 2)))


def global_nrmse(observed, simulated):
    """Return global RMSE divided by the global mean observed yield."""
    merged = _merge_observed_simulated(observed, simulated)
    obs_mean = float(np.mean(merged["observed_yield"].astype(float).to_numpy()))
    if obs_mean == 0:
        raise ValueError("zero mean observed yield")
    return global_rmse(observed, simulated) / obs_mean


def location_mean_rmse(observed, simulated):
    """Return mean location RMSE and a per-location RMSE table."""
    merged = _merge_observed_simulated(observed, simulated)
    rows = []
    for location_index, group in merged.groupby("location_index", sort=True):
        obs_values = group["observed_yield"].astype(float).to_numpy()
        sim_values = group["simulated_yield"].astype(float).to_numpy()
        rows.append(
            {
                "location_index": str(location_index),
                "rmse": float(np.sqrt(np.mean((sim_values - obs_values) ** 2))),
            }
        )
    by_location = pd.DataFrame(rows, columns=["location_index", "rmse"])
    return float(by_location["rmse"].mean()), by_location


def location_mean_nrmse(observed, simulated):
    """Return mean location NRMSE and a per-location NRMSE table."""
    merged = _merge_observed_simulated(observed, simulated)

    rows = []
    for location_index, group in merged.groupby("location_index", sort=True):
        obs_values = group["observed_yield"].astype(float).to_numpy()
        sim_values = group["simulated_yield"].astype(float).to_numpy()
        obs_mean = float(np.mean(obs_values))
        if obs_mean == 0:
            raise ValueError(f"zero mean observed yield for location_index={location_index}")
        rmse = float(np.sqrt(np.mean((sim_values - obs_values) ** 2)))
        rows.append(
            {
                "location_index": str(location_index),
                "rmse": rmse,
                "observed_mean": obs_mean,
                "nrmse": rmse / obs_mean,
            }
        )

    by_location = pd.DataFrame(rows, columns=["location_index", "rmse", "observed_mean", "nrmse"])
    return float(by_location["nrmse"].mean()), by_location
