"""External input file loaders for AquaCrop pipeline runs."""

from functools import lru_cache

import numpy as np
import pandas as pd

from .datasets import LocationClimateInputs
from .datasets import SoilHydraulicProperties
from .paths import AquaCropInputPaths


def load_crop_parameters(paths: AquaCropInputPaths, crop_file_name: str = "MaizeGDD.CRO") -> np.ndarray:
    """Load crop parameter values from a user-selected AquaCrop CRO file."""
    return np.loadtxt(
        paths.aquacrop_data_subdir / crop_file_name,
        dtype="str",
        usecols=0,
        encoding="unicode_escape",
    )[1:].astype(float)


def load_calibration_table(paths: AquaCropInputPaths) -> pd.DataFrame:
    """Load the AquaCrop calibration parameter table."""
    return pd.read_csv(paths.calibration_csv, dtype=str)


def load_location_metadata(paths: AquaCropInputPaths, filename: str = "location_metadata.csv") -> pd.DataFrame:
    """Load location-level simulation metadata."""
    return pd.read_csv(paths.input_root / filename, dtype={"location_index": str})


def load_fertility_rates(paths: AquaCropInputPaths) -> pd.DataFrame:
    """Load regional fertility rates."""
    return pd.read_csv(paths.fertility_dir / "df_Fert_US.csv")


def load_state_yield_csv(paths: AquaCropInputPaths, state_abbr: str) -> pd.DataFrame:
    """Load legacy state-level yield CSV."""
    return pd.read_csv(paths.yield_data_dir / f"Corn_{state_abbr}_county.csv")


def load_location_climate_arrays(paths: AquaCropInputPaths, location_index: str) -> LocationClimateInputs:
    """Load location climate arrays."""
    prefix = str(location_index)
    return LocationClimateInputs(
        tmin=np.load(paths.climate_dir / f"{prefix}_tmmn.npy"),
        tmax=np.load(paths.climate_dir / f"{prefix}_tmmx.npy"),
        precp=np.round(np.load(paths.climate_dir / f"{prefix}_pr.npy"), 2),
        ETo=np.round(np.load(paths.climate_dir / f"{prefix}_pet.npy"), 2),
    )


@lru_cache(maxsize=8)
def _load_co2_table_cached(co2_path):
    years = np.loadtxt(co2_path, dtype="str", usecols=0, skiprows=3).astype(float)
    values = np.loadtxt(co2_path, dtype="str", usecols=1, skiprows=3).astype(float)
    return {int(year): float(value) for year, value in zip(years, values)}


def load_co2_table(paths: AquaCropInputPaths, co2_file_name: str = "RCP4-5.CO2") -> dict[int, float]:
    """Load CO2 values keyed by year."""
    return dict(_load_co2_table_cached(paths.aquacrop_data_subdir / co2_file_name))


def get_year_co2(co2_table: dict[int, float], year: int, co2_file_name: str = "CO2 table") -> float:
    """Return the CO2 value for a year or raise a clear error."""
    co2_current = co2_table.get(int(year), None)
    if co2_current is None:
        raise ValueError(f"Missing CO2 value for year={year} in {co2_file_name}")
    return co2_current


def load_soil_rew_cn(paths: AquaCropInputPaths, texture: str) -> tuple[float, float]:
    """Load top-soil REW and curve number values from a SOL file."""
    sol_path = paths.aquacrop_data_subdir / f"{texture}.SOL"
    rew = float(np.loadtxt(sol_path, dtype="str", usecols=0)[3])
    cn = float(np.loadtxt(sol_path, dtype="str", usecols=0, skiprows=2)[0])
    return rew, cn


def load_soil_hydraulic_properties(paths: AquaCropInputPaths, texture: str) -> SoilHydraulicProperties:
    """Load hydraulic property arrays from an AquaCrop SOL file."""
    sol_path = paths.aquacrop_data_subdir / f"{texture}.SOL"
    return SoilHydraulicProperties(
        th_sat=np.loadtxt(sol_path, dtype="str", usecols=1, skiprows=8).astype(float) / 100,
        th_fc=np.loadtxt(sol_path, dtype="str", usecols=2, skiprows=8).astype(float) / 100,
        th_wp=np.loadtxt(sol_path, dtype="str", usecols=3, skiprows=8).astype(float) / 100,
        rew=float(np.loadtxt(sol_path, dtype="str", usecols=0)[3]),
        ksat=np.loadtxt(sol_path, dtype="str", usecols=4, skiprows=8).astype(float),
        penetrability=np.loadtxt(sol_path, dtype="str", usecols=5, skiprows=8).astype(float),
    )
