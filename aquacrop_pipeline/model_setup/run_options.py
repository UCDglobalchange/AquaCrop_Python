"""Run option preparation for AquaCrop model setup."""

import math


def prepare_run_options(*, irrigation_method, Fert_rate, Fert_or_not):
    """Prepare fertility stress and irrigation method flags."""
    if Fert_or_not is True:
        fert_stress_ggcmi = 1 - 0.919039 * math.exp(-0.00686265 * Fert_rate - 0.378409)
    elif Fert_or_not is False:
        fert_stress_ggcmi = 1
    else:
        raise ValueError(f"Fert_or_not must be True or False, got {Fert_or_not!r}")

    return {
        "Fert_stress_GGCMI": fert_stress_ggcmi,
        "IrrMethod": int(irrigation_method),
    }
