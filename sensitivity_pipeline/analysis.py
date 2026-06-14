"""Sobol sensitivity-index analysis for completed SA simulation outputs."""

import math
from pathlib import Path

import numpy as np
import pandas as pd

from .samples import sobol_group_size


def ensure_complete_trial_outputs(output_dir, *, sa_job_name, total_samples, chunk_size):
    """Validate that all trial outputs exist and cover all expected sample ids."""
    output_dir = Path(output_dir)
    total_samples = int(total_samples)
    chunk_size = int(chunk_size)
    if total_samples < 0:
        raise ValueError("total_samples must be non-negative")
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    expected_trials = int(math.ceil(total_samples / chunk_size)) if total_samples else 0
    problems = []
    for trial_id in range(1, expected_trials + 1):
        start = (trial_id - 1) * chunk_size
        end = min(trial_id * chunk_size, total_samples)
        expected_ids = np.arange(start, end, dtype=int)
        trial_file = output_dir / f"SA_{sa_job_name}_trial_{trial_id:03d}_outputs.npz"
        if not trial_file.exists():
            problems.append(
                f"trial {trial_id}: missing output file {trial_file.name}; "
                f"expected sample_id {start}-{end - 1}"
            )
            continue

        try:
            with np.load(trial_file, allow_pickle=False) as data:
                if not {"sample_id", "yield_"}.issubset(data.files):
                    problems.append(f"trial {trial_id}: {trial_file.name} is missing sample_id or yield_")
                    continue
                sample_id = np.asarray(data["sample_id"], dtype=int)
                yield_values = np.asarray(data["yield_"], dtype=float)
        except Exception as error:
            problems.append(f"trial {trial_id}: could not read {trial_file.name}: {error}")
            continue

        if sample_id.ndim != 1:
            problems.append(f"trial {trial_id}: sample_id is not 1D in {trial_file.name}")
            continue
        if yield_values.ndim != 2:
            problems.append(f"trial {trial_id}: yield_ is not 2D in {trial_file.name}")
            continue
        if len(sample_id) != yield_values.shape[0]:
            problems.append(
                f"trial {trial_id}: len(sample_id)={len(sample_id)} but yield_ rows={yield_values.shape[0]}"
            )
            continue
        if len(np.unique(sample_id)) != len(sample_id):
            problems.append(f"trial {trial_id}: repeated sample_id values in {trial_file.name}")

        actual_set = set(int(value) for value in sample_id.tolist())
        expected_set = set(int(value) for value in expected_ids.tolist())
        missing = sorted(expected_set - actual_set)
        extra = sorted(actual_set - expected_set)
        if missing:
            problems.append(f"trial {trial_id}: missing sample_id {_format_ids(missing)}")
        if extra:
            problems.append(f"trial {trial_id}: unexpected sample_id {_format_ids(extra)}")

    if problems:
        raise ValueError("Incomplete sensitivity outputs:\n" + "\n".join(problems))
    return True


def analyze_sobol_indices(
    merged_npz,
    problem,
    *,
    output_dir,
    sa_job_name,
    calc_second_order=True,
    analyzer=None,
    plotter=None,
):
    """Analyze Sobol S1/ST indices from merged SA outputs."""
    merged_npz = Path(merged_npz)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    sample_id, outputs = _load_merged_outputs(merged_npz)
    order = np.argsort(sample_id)
    sample_id = sample_id[order]
    outputs = outputs[order, :]
    expected = np.arange(int(sample_id.min()), int(sample_id.max()) + 1, dtype=int)
    if not np.array_equal(sample_id, expected):
        missing = sorted(set(expected.tolist()) - set(sample_id.tolist()))
        raise ValueError(f"Merged output sample_id is not continuous; missing sample_id {_format_ids(missing)}")

    y_scalar = np.nanmean(outputs, axis=1)
    bad_mask = ~np.isfinite(y_scalar)
    if bad_mask.any():
        bad_ids = sample_id[bad_mask]
        raise ValueError(f"Aggregated output contains non-finite values for sample_id {_format_ids(bad_ids.tolist())}")

    block_size = sobol_group_size(problem["num_vars"], calc_second_order=calc_second_order)
    if len(y_scalar) % block_size != 0:
        raise ValueError(
            f"Sample size {len(y_scalar)} is not divisible by Sobol block size {block_size}; "
            "check SOBOL_CALC_SECOND_ORDER and sample generation settings"
        )

    if analyzer is None:
        try:
            from SALib.analyze import sobol
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError("SALib is required to analyze Sobol sensitivity indices") from exc
        analyzer = sobol.analyze
    sobol_result = analyzer(
        problem,
        y_scalar,
        calc_second_order=calc_second_order,
        print_to_console=False,
    )
    result = pd.DataFrame(
        {
            "parameter": problem["names"],
            "S1": sobol_result["S1"],
            "S1_conf": sobol_result["S1_conf"],
            "ST": sobol_result["ST"],
            "ST_conf": sobol_result["ST_conf"],
        }
    )
    csv_path = output_dir / f"SA_{sa_job_name}_Sobol_Indices.csv"
    plot_path = output_dir / f"SA_{sa_job_name}_Sobol_S1_ST.png"
    result.to_csv(csv_path, index=False)
    if plotter is None:
        plotter = plot_sobol_indices
    plotter(result, plot_path)
    return {"csv": csv_path, "plot": plot_path}


def plot_sobol_indices(result, output_png):
    """Plot S1 and ST Sobol indices with confidence intervals."""
    try:
        import matplotlib
        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError("matplotlib is required to plot Sobol sensitivity indices") from exc

    output_png = Path(output_png)
    output_png.parent.mkdir(parents=True, exist_ok=True)
    x = np.arange(len(result))
    fig, axes = plt.subplots(2, 1, figsize=(max(8, len(result) * 0.45), 8), sharex=True)
    axes[0].bar(x, result["S1"], yerr=result["S1_conf"])
    axes[0].set_title("Sobol first-order index (S1)")
    axes[0].set_ylabel("S1")
    axes[0].grid(axis="y", alpha=0.3)
    axes[1].bar(x, result["ST"], yerr=result["ST_conf"])
    axes[1].set_title("Sobol total-order index (ST)")
    axes[1].set_ylabel("ST")
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(result["parameter"], rotation=90)
    fig.tight_layout()
    fig.savefig(output_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_png


def _load_merged_outputs(merged_npz):
    with np.load(merged_npz, allow_pickle=False) as data:
        if not {"sample_id", "yield_"}.issubset(data.files):
            raise ValueError(f"{merged_npz} is missing sample_id or yield_")
        sample_id = np.asarray(data["sample_id"], dtype=int)
        outputs = np.asarray(data["yield_"], dtype=float)
    if sample_id.ndim != 1:
        raise ValueError("Merged output sample_id must be 1D")
    if outputs.ndim != 2:
        raise ValueError("Merged output yield_ must be 2D")
    if len(sample_id) != outputs.shape[0]:
        raise ValueError(f"Merged output has {len(sample_id)} sample ids but {outputs.shape[0]} output rows")
    if len(np.unique(sample_id)) != len(sample_id):
        raise ValueError("Merged output has duplicate sample_id values")
    return sample_id, outputs


def _format_ids(values, max_items=10):
    values = [int(value) for value in values]
    if not values:
        return "[]"
    shown = ", ".join(str(value) for value in values[:max_items])
    if len(values) > max_items:
        return f"{shown}, ..."
    return shown
