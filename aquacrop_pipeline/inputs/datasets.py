"""Structured input datasets returned by AquaCrop loaders."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class LocationClimateInputs:
    """Location climate arrays before yearly slicing."""

    tmin: np.ndarray
    tmax: np.ndarray
    precp: np.ndarray
    ETo: np.ndarray


@dataclass(frozen=True)
class SoilHydraulicProperties:
    """Hydraulic properties loaded from an AquaCrop SOL file."""

    th_sat: np.ndarray
    th_fc: np.ndarray
    th_wp: np.ndarray
    rew: float
    ksat: np.ndarray
    penetrability: np.ndarray
