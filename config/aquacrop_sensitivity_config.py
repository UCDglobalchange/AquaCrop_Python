"""User-editable AquaCrop Sobol sensitivity-analysis configuration."""


# Sensitivity-analysis job name used in generated file names:
#   OUTPUT/sensitivity/SA_{SA_Job_Name}_Par_Sample.npy
#   OUTPUT/sensitivity/SA_{SA_Job_Name}_trial_{trial_id}_outputs.npz
# Use a different name to keep multiple SA experiments separate.
SA_Job_Name = "Sobol_1"


# AquaCrop input paths, crop/CO2 files, climate start year, management,
# irrigation, and fertility are all defined in config/aquacrop_input_config.py.
#
# Sensitivity-analysis input files live under INPUT/sensitivity:
#   AquaCrop_SA_Par_list.csv
#   sensitivity_locations.csv


# Used when a row in AquaCrop_SA_Par_list.csv leaves the "range" column blank.
# The range rule is shared with calibration:
# default +/- range, merged with lo_bound/up_bound, then clipped by
# abs_lo_bound/abs_up_bound.
DEFAULT_RANGE_FRACTION = 0.3


# Sobol/Saltelli sample settings.
# SALib Saltelli output rows are:
#   N * (2D + 2) when SOBOL_CALC_SECOND_ORDER is True
#   N * (D + 2) when SOBOL_CALC_SECOND_ORDER is False
SOBOL_BASE_SAMPLE_SIZE = 2048
SOBOL_CALC_SECOND_ORDER = True


# Each Slurm array task evaluates one chunk. The default keeps chunk boundaries
# aligned to complete Sobol/Saltelli groups:
#   chunk_size = SA_CHUNK_MULTIPLIER * (2D + 2)
SA_CHUNK_MULTIPLIER = 5
SAVE_EVERY = 10


# If True, the first simulated year from each location is removed from each
# sample output vector. Keep this consistent with calibration if comparing the
# two pipelines.
DROP_FIRST_SIMULATION_YEAR = True
