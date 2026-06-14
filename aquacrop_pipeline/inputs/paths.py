"""Input path configuration for AquaCrop pipeline runs."""

import os
from dataclasses import dataclass
from pathlib import Path


DEFAULT_INPUT_ROOT_NAME = "INPUT"


@dataclass(frozen=True)
class AquaCropInputPaths:
    """All external input locations derived from a single input root."""

    input_root: Path
    data_dir: Path | None = None
    climate_dir: Path | None = None
    fertility_dir: Path | None = None
    yield_data_dir: Path | None = None
    calibration_csv: Path | None = None
    soil_input_csv: Path | None = None
    crop_calendar_csv: Path | None = None
    customized_parameters_csv: Path | None = None

    def __post_init__(self):
        input_root = Path(self.input_root)
        object.__setattr__(self, "input_root", input_root)
        object.__setattr__(self, "data_dir", Path(self.data_dir) if self.data_dir is not None else input_root / "DATA")
        object.__setattr__(
            self, "climate_dir", Path(self.climate_dir) if self.climate_dir is not None else input_root / "climate"
        )
        object.__setattr__(
            self, "fertility_dir", Path(self.fertility_dir) if self.fertility_dir is not None else input_root / "fertility"
        )
        object.__setattr__(
            self, "yield_data_dir", Path(self.yield_data_dir) if self.yield_data_dir is not None else input_root / "yield"
        )
        object.__setattr__(
            self,
            "calibration_csv",
            Path(self.calibration_csv) if self.calibration_csv is not None else input_root / "AquaCrop_Par_list.csv",
        )
        object.__setattr__(
            self,
            "soil_input_csv",
            Path(self.soil_input_csv) if self.soil_input_csv is not None else input_root / "soil_inputs.csv",
        )
        object.__setattr__(
            self,
            "crop_calendar_csv",
            Path(self.crop_calendar_csv) if self.crop_calendar_csv is not None else input_root / "crop_calendar.csv",
        )
        object.__setattr__(
            self,
            "customized_parameters_csv",
            Path(self.customized_parameters_csv)
            if self.customized_parameters_csv is not None
            else input_root / "customized_parameters.csv",
        )

    @classmethod
    def from_input_root(cls, input_root: Path | str):
        """Build path config from one user-provided input root."""
        return cls(input_root=Path(input_root))

    @classmethod
    def from_environment(cls, *, repo_root: Path | None = None):
        """Build path config from AQUACROP_INPUT_ROOT with a local fallback."""
        if repo_root is None:
            repo_root = Path(__file__).resolve().parents[2]
        default_input_root = repo_root / DEFAULT_INPUT_ROOT_NAME
        return cls.from_input_root(os.environ.get("AQUACROP_INPUT_ROOT", default_input_root))

    @property
    def aquacrop_data_subdir(self) -> Path:
        """Return the AquaCrop DATA directory."""
        return self.data_dir
