"""User-editable AquaCrop calibration configuration."""

from calibration_pipeline.objective import location_mean_nrmse


# AquaCrop input paths, crop/CO2 files, climate start year, management,
# irrigation, and fertility are all defined in config/aquacrop_input_config.py.
#
# Calibration input files live under INPUT/calibration:
#   AquaCrop_Par_list.csv
#   calibration_locations.csv
#   observed_yield.csv


# If True, the first simulated year from each location is removed before
# comparing simulation and observation.
DROP_FIRST_SIMULATION_YEAR = True


# Used when a row in AquaCrop_Par_list.csv leaves the "range" column blank.
DEFAULT_RANGE_FRACTION = 0.3


# Objective function signature:
#   objective_function(observed, simulated) -> value
# or:
#   objective_function(observed, simulated) -> (value, diagnostics_df)
OBJECTIVE_FUNCTION = location_mean_nrmse


# Calibration job name used in SpotPy database and plot output file names.
# Use a different name to keep multiple calibration experiments separate.
Calibration_Job_Name = "SCEUA_AquaCrop"


# SpotPy database format. SCE-UA repetition counts and parallel mode are usually
# chosen in the Slurm job command and can be overridden by CLI.
SPOTPY_DBFORMAT = "csv"
