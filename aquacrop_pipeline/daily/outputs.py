"""Output containers for daily AquaCrop simulation arrays."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DailyOutputs:
    """Mutable output arrays populated after the daily steps run."""

    values: dict[str, Any] = field(default_factory=dict)

