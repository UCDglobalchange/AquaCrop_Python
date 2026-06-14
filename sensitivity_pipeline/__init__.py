"""Sobol sensitivity-analysis extension for the AquaCrop pipeline."""

from .config import SensitivityConfig
from .analysis import analyze_sobol_indices
from .analysis import ensure_complete_trial_outputs
from .outputs import merge_chunk_outputs
from .runner import evaluate_parameter_sample_chunk
from .runner import run_sensitivity_sample
from .samples import build_sobol_problem
from .samples import generate_sobol_parameter_samples
from .samples import get_chunk_bounds
from .samples import sobol_chunk_size

__all__ = [
    "SensitivityConfig",
    "analyze_sobol_indices",
    "build_sobol_problem",
    "ensure_complete_trial_outputs",
    "evaluate_parameter_sample_chunk",
    "generate_sobol_parameter_samples",
    "get_chunk_bounds",
    "merge_chunk_outputs",
    "run_sensitivity_sample",
    "sobol_chunk_size",
]
