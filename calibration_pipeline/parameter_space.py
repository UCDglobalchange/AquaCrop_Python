"""Calibration parameter table handling."""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd


def _read_table(calibration_table):
    if isinstance(calibration_table, (str, Path)):
        return pd.read_csv(calibration_table, dtype=str)
    return calibration_table.copy()


def load_calibration_specs(calibration_table, *, crop_para=None, default_range_fraction=0.3):
    """Load ordered crop-parameter calibration specs from AquaCrop_Par_list.csv."""
    df = _read_table(calibration_table)
    required_columns = {"Par", "crop_para_index", "default"}
    missing_columns = required_columns.difference(df.columns)
    if missing_columns:
        raise ValueError(f"Calibration table is missing columns: {sorted(missing_columns)}")

    df["Par"] = df["Par"].astype(str).str.strip()
    df = df[(df["Par"] != "") & (df["Par"].notna())].copy()
    for column in ["range", "lo_bound", "up_bound", "abs_lo_bound", "abs_up_bound"]:
        if column not in df.columns:
            df[column] = np.nan
    for column in ["crop_para_index", "default", "range", "lo_bound", "up_bound", "abs_lo_bound", "abs_up_bound"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    if df["Par"].duplicated().any():
        duplicates = sorted(df.loc[df["Par"].duplicated(), "Par"].unique())
        raise ValueError(f"Calibration table has duplicate Par values: {duplicates}")
    if df["crop_para_index"].isna().any():
        raise ValueError("Calibration table has non-numeric crop_para_index values")
    if df["crop_para_index"].duplicated().any():
        duplicates = sorted(df.loc[df["crop_para_index"].duplicated(), "crop_para_index"].astype(int).unique())
        raise ValueError(f"Calibration table has duplicate crop_para_index values: {duplicates}")
    if default_range_fraction < 0:
        raise ValueError("default_range_fraction must be non-negative")

    specs = []
    for _, row in df.iterrows():
        crop_para_index = int(row["crop_para_index"])
        if crop_para_index < 0:
            raise ValueError(f"Invalid crop_para_index for {row['Par']!r}: {crop_para_index}")
        if crop_para is not None:
            if crop_para_index >= len(crop_para):
                raise ValueError(
                    f"crop_para_index {crop_para_index} for {row['Par']!r} is outside crop_para length {len(crop_para)}"
                )
            crop_default = float(crop_para[crop_para_index])
        else:
            crop_default = None

        default = row["default"]
        if pd.isna(default):
            raise ValueError(f"Calibration row {row['Par']!r} has no numeric default")
        default = float(default)
        if crop_default is not None and not np.isclose(default, crop_default):
            warnings.warn(
                f"Calibration default for {row['Par']!r} ({default}) differs from crop_para[{crop_para_index}] "
                f"({crop_default})",
                stacklevel=2,
            )

        range_fraction = default_range_fraction if pd.isna(row["range"]) else float(row["range"])
        if range_fraction < 0:
            raise ValueError(f"range for {row['Par']!r} must be non-negative")
        range_a_low = default * (1 - range_fraction)
        range_a_high = default * (1 + range_fraction)
        low_bound = row["lo_bound"]
        high_bound = row["up_bound"]
        range_b_low = range_a_low if pd.isna(low_bound) else min(range_a_low, float(low_bound))
        range_b_high = range_a_high if pd.isna(high_bound) else max(range_a_high, float(high_bound))
        absolute_low = row["abs_lo_bound"]
        absolute_high = row["abs_up_bound"]
        final_low = range_b_low if pd.isna(absolute_low) else max(range_b_low, float(absolute_low))
        final_high = range_b_high if pd.isna(absolute_high) else min(range_b_high, float(absolute_high))
        if not np.isfinite(final_low) or not np.isfinite(final_high) or final_low >= final_high:
            raise ValueError(f"Invalid calibration bounds for {row['Par']!r}: low={final_low}, high={final_high}")
        specs.append(
            {
                "par": row["Par"],
                "crop_para_index": crop_para_index,
                "low": float(final_low),
                "high": float(final_high),
                "default": default,
                "range": float(range_fraction),
            }
        )

    if not specs:
        raise ValueError("No calibration parameter rows found in calibration table")
    return specs
