"""Mutable model state passed through AquaCrop daily simulation steps."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DailyState:
    """State variables updated sequentially by the daily AquaCrop steps.

    This mirrors the current single-function model flow: each step may update
    variables that later steps consume. The flexible ``values`` mapping keeps
    the first refactor behavior-preserving while we identify stable fields.
    """

    day: int = 0
    values: dict[str, Any] = field(default_factory=dict)

