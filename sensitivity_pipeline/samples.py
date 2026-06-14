"""Sobol sample generation helpers for sensitivity-analysis runs."""

from pathlib import Path

import numpy as np


def build_sobol_problem(parameter_specs):
    """Build a SALib problem dictionary from ordered parameter specs."""
    specs = list(parameter_specs)
    if not specs:
        raise ValueError("At least one sensitivity parameter spec is required")
    names = [str(spec["par"]) for spec in specs]
    bounds = [[float(spec["low"]), float(spec["high"])] for spec in specs]
    return {
        "num_vars": len(specs),
        "names": names,
        "bounds": bounds,
    }


def generate_sobol_parameter_samples(
    problem,
    *,
    base_sample_size,
    calc_second_order=True,
    seed=None,
    sampler=None,
):
    """Generate Sobol/Saltelli parameter samples.

    A sampler can be injected for tests. Without an injected sampler, this uses
    SALib's Saltelli sampler so the output shape matches the legacy workflow:
    N * (2D + 2) rows when second-order indices are enabled.
    """
    base_sample_size = int(base_sample_size)
    if base_sample_size <= 0:
        raise ValueError("base_sample_size must be positive")
    if int(problem["num_vars"]) <= 0:
        raise ValueError("problem must include at least one variable")
    if seed is not None:
        np.random.seed(int(seed))
    if sampler is None:
        try:
            from SALib.sample import saltelli
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError("SALib is required to generate Sobol parameter samples") from exc
        sampler = saltelli.sample
    samples = sampler(problem, base_sample_size, calc_second_order=calc_second_order)
    samples = np.asarray(samples, dtype=float)
    if samples.ndim != 2 or samples.shape[1] != int(problem["num_vars"]):
        raise ValueError(
            f"Sobol sample array shape {samples.shape} does not match num_vars={problem['num_vars']}"
        )
    return samples


def save_parameter_samples(samples, path):
    """Save parameter samples to a NumPy file and return the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, np.asarray(samples, dtype=float))
    return path


def load_parameter_samples(path):
    """Load parameter samples from a NumPy file."""
    return np.load(Path(path))


def sobol_group_size(num_parameters, *, calc_second_order=True):
    """Return rows per Sobol base sample for the SALib Saltelli design."""
    num_parameters = int(num_parameters)
    if num_parameters <= 0:
        raise ValueError("num_parameters must be positive")
    if calc_second_order:
        return 2 * num_parameters + 2
    return num_parameters + 2


def sobol_chunk_size(num_parameters, *, chunk_multiplier=5, calc_second_order=True):
    """Return an SA chunk size aligned to complete Sobol/Saltelli groups."""
    chunk_multiplier = int(chunk_multiplier)
    if chunk_multiplier <= 0:
        raise ValueError("chunk_multiplier must be positive")
    return chunk_multiplier * sobol_group_size(num_parameters, calc_second_order=calc_second_order)


def get_chunk_bounds(total_samples, trial_id, chunk_size):
    """Return zero-based [start, end) bounds for a one-based Slurm array trial."""
    total_samples = int(total_samples)
    trial_id = int(trial_id)
    chunk_size = int(chunk_size)
    if total_samples < 0:
        raise ValueError("total_samples must be non-negative")
    if trial_id <= 0:
        raise ValueError("trial_id must be a positive one-based array index")
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    start = (trial_id - 1) * chunk_size
    end = min(trial_id * chunk_size, total_samples)
    if start > total_samples:
        start = total_samples
    return start, end
