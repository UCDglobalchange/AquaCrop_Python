"""Failure logging helpers for sensitivity-analysis runs."""

import json
import os
import time
import traceback
from pathlib import Path


def append_sensitivity_failure_log(path, *, sample_id, parameter_vector, error):
    """Append one sensitivity-analysis failure record as JSONL."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sample_id": int(sample_id),
        "rank": _mpi_rank(),
        "x": [float(value) for value in parameter_vector],
        "error": str(error),
        "traceback": traceback.format_exc(),
    }
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")
        file.flush()
        os.fsync(file.fileno())


def _mpi_rank():
    try:
        from mpi4py import MPI
    except Exception:
        return 0
    return MPI.COMM_WORLD.Get_rank()
