"""User-editable calibration configuration primitives."""

from dataclasses import dataclass
from pathlib import Path

from .objective import location_mean_nrmse


@dataclass(frozen=True)
class CalibrationConfig:
    """Paths and switches for the calibration extension."""

    input_root: Path
    output_root: Path
    drop_first_simulation_year: bool = True
    penalty_value: float = 1e9
    calibration_job_name: str = "SCEUA_AquaCrop"
    spotpy_dbformat: str = "csv"
    spotpy_parallel: str = "seq"
    sceua_repetitions: int = 15000
    sceua_ngs: int = 50
    default_range_fraction: float = 0.3
    objective_function: object = location_mean_nrmse

    def __post_init__(self):
        input_root = Path(self.input_root)
        output_root = Path(self.output_root)
        object.__setattr__(self, "input_root", input_root)
        object.__setattr__(self, "output_root", output_root)
        if self.default_range_fraction < 0:
            raise ValueError("default_range_fraction must be non-negative")

    @property
    def calibration_root(self) -> Path:
        return self.input_root / "calibration"

    @property
    def calibration_locations_csv(self) -> Path:
        return self.calibration_root / "calibration_locations.csv"

    @property
    def observed_yield_csv(self) -> Path:
        return self.calibration_root / "observed_yield.csv"

    @property
    def failure_log_jsonl(self) -> Path:
        return self.output_root / "calibration_failures.jsonl"

    @property
    def failure_log_csv(self) -> Path:
        return self.failure_log_jsonl
