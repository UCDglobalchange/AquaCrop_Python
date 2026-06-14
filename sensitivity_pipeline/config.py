"""Configuration objects for Sobol sensitivity-analysis runs."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SensitivityConfig:
    """Resolved paths and settings for one sensitivity-analysis experiment."""

    input_root: Path
    output_root: Path
    sa_job_name: str

    @property
    def sensitivity_input_root(self) -> Path:
        return Path(self.input_root) / "sensitivity"

    @property
    def sensitivity_output_root(self) -> Path:
        return Path(self.output_root) / "sensitivity"

    @property
    def parameter_csv(self) -> Path:
        return self.sensitivity_input_root / "AquaCrop_SA_Par_list.csv"

    @property
    def locations_csv(self) -> Path:
        return self.sensitivity_input_root / "sensitivity_locations.csv"

    @property
    def sample_npy(self) -> Path:
        return self.sensitivity_output_root / f"SA_{self.sa_job_name}_Par_Sample.npy"

    @property
    def all_outputs_npz(self) -> Path:
        return self.sensitivity_output_root / f"SA_{self.sa_job_name}_All_Outputs.npz"

    @property
    def all_outputs_csv(self) -> Path:
        return self.sensitivity_output_root / f"SA_{self.sa_job_name}_All_Outputs.csv"

    def trial_output_npz(self, trial_id: int) -> Path:
        return self.sensitivity_output_root / f"SA_{self.sa_job_name}_trial_{int(trial_id):03d}_outputs.npz"

    def trial_partial_pickle(self, trial_id: int) -> Path:
        return self.sensitivity_output_root / f"SA_{self.sa_job_name}_trial_{int(trial_id):03d}_partial.pkl"

    def trial_failure_jsonl(self, trial_id: int) -> Path:
        return self.sensitivity_output_root / f"SA_{self.sa_job_name}_trial_{int(trial_id):03d}_errors.jsonl"
