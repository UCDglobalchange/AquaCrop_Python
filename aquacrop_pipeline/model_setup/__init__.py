"""Model-level setup helpers before the AquaCrop year loop."""

from .calibration import prepare_calibrated_crop_parameters
from .crop_parameters import apply_customized_crop_parameters
from .crop_parameters import prepare_crop_parameters_from_cro
from .crop_parameters import prepare_simulation_crop_parameters
from .run_options import prepare_run_options
from .soil_profile import prepare_soil_profile
from .static_parameters import determine_water_table_presence
from .static_parameters import prepare_static_model_parameters

__all__ = [
    "determine_water_table_presence",
    "apply_customized_crop_parameters",
    "prepare_calibrated_crop_parameters",
    "prepare_crop_parameters_from_cro",
    "prepare_run_options",
    "prepare_simulation_crop_parameters",
    "prepare_soil_profile",
    "prepare_static_model_parameters",
]
