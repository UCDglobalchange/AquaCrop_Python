"""Output helpers for sensitivity-analysis runs."""

from pathlib import Path

import numpy as np
import pandas as pd


def merge_chunk_outputs(output_dir, *, sa_job_name, output_npz=None, output_csv=None):
    """Merge all trial-level sensitivity outputs for one SA job name."""
    output_dir = Path(output_dir)
    files = sorted(output_dir.glob(f"SA_{sa_job_name}_trial_*_outputs.npz"))
    if not files:
        raise FileNotFoundError(f"No SA_{sa_job_name}_trial_*_outputs.npz files found in {output_dir}")

    sample_ids = []
    yield_rows = []
    for file in files:
        data = np.load(file)
        ids = np.asarray(data["sample_id"], dtype=int)
        values = np.asarray(data["yield_"], dtype=float)
        if values.shape[0] != ids.shape[0]:
            raise ValueError(f"{file} has {ids.shape[0]} sample ids but {values.shape[0]} output rows")
        sample_ids.append(ids)
        yield_rows.append(values)

    merged_sample_ids = np.concatenate(sample_ids)
    merged_yield = np.vstack(yield_rows)
    order = np.argsort(merged_sample_ids)
    merged_sample_ids = merged_sample_ids[order]
    merged_yield = merged_yield[order, :]
    if len(np.unique(merged_sample_ids)) != len(merged_sample_ids):
        raise ValueError(f"Duplicate sample ids found while merging SA outputs for sa_job_name={sa_job_name!r}")

    if output_npz is None:
        output_npz = output_dir / f"SA_{sa_job_name}_All_Outputs.npz"
    if output_csv is None:
        output_csv = output_dir / f"SA_{sa_job_name}_All_Outputs.csv"
    output_npz = Path(output_npz)
    output_csv = Path(output_csv)
    output_npz.parent.mkdir(parents=True, exist_ok=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output_npz, sample_id=merged_sample_ids, yield_=merged_yield)

    columns = {"sample_id": merged_sample_ids}
    for index in range(merged_yield.shape[1]):
        columns[f"output_{index}"] = merged_yield[:, index]
    pd.DataFrame(columns).to_csv(output_csv, index=False)
    return {"npz": output_npz, "csv": output_csv}
