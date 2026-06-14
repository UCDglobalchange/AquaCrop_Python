"""Calibration output plots based on SpotPy result CSV files."""

from pathlib import Path

import pandas as pd


def load_spotpy_results(results_csv):
    """Load SpotPy CSV output as a DataFrame."""
    results = pd.read_csv(results_csv)
    if "like1" not in results.columns:
        raise ValueError("SpotPy results CSV must contain a like1 column")
    return results


def _simulation_columns(results):
    columns = [column for column in results.columns if str(column).startswith("sim")]
    if not columns:
        raise ValueError("SpotPy results CSV does not contain simulation columns starting with 'sim'")
    return columns


def create_calibration_plots(results_csv, observed_yield, *, output_dir, output_prefix="SCEUA_AquaCrop"):
    """Create objective trace and best simulation plots from SpotPy CSV output."""
    try:
        import matplotlib
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError("matplotlib is required to create calibration plots") from exc

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    results = load_spotpy_results(results_csv)

    objective_trace_png = output_dir / f"{output_prefix}_objective_trace.png"
    best_simulation_png = output_dir / f"{output_prefix}_best_simulation.png"

    fig = plt.figure(figsize=(9, 5))
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(results["like1"].astype(float).to_numpy(), color="black", linewidth=1.2)
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Objective value")
    ax.set_title("Calibration objective trace")
    fig.tight_layout()
    fig.savefig(objective_trace_png, dpi=300)
    plt.close(fig)

    best_index = results["like1"].astype(float).idxmin()
    best_objective = float(results.loc[best_index, "like1"])
    sim_columns = _simulation_columns(results)
    best_simulation = results.loc[best_index, sim_columns].astype(float).to_numpy()
    observed_values = observed_yield["observed_yield"].astype(float).to_numpy()
    if len(best_simulation) != len(observed_values):
        raise ValueError(
            f"Best simulation length {len(best_simulation)} does not match observed yield length {len(observed_values)}"
        )

    fig = plt.figure(figsize=(9, 6))
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(best_simulation, color="black", linestyle="solid", label=f"Best objective={best_objective:.4g}")
    ax.plot(observed_values, "r.", markersize=4, label="Observation")
    ax.set_xlabel("Observation index")
    ax.set_ylabel("Yield")
    ax.set_title("Best simulation vs observation")
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(best_simulation_png, dpi=300)
    plt.close(fig)

    return {
        "objective_trace_png": objective_trace_png,
        "best_simulation_png": best_simulation_png,
        "best_objective": best_objective,
    }
