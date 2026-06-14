"""Read-only inputs used by the AquaCrop daily simulation steps."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DailyContext:
    """Container for inputs and parameters shared by daily steps.

    The first extraction phase keeps this intentionally flexible because the
    original AquaCrop code has many cross-step variables. Later phases can move
    stable groups from ``values`` into explicit fields.
    """

    day_num_year: int
    values: dict[str, Any] = field(default_factory=dict)

