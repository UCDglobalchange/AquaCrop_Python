"""User-editable AquaCrop-only simulation input configuration.

This config is a Python script on purpose: users can edit paths and settings
directly, while comments document the required file formats.
"""

from pathlib import Path

from aquacrop_pipeline.inputs import AquaCropInputPaths


# Project-level folder layout:
#
#   PROJECT_ROOT/
#     aquacrop_pipeline/
#     config/
#     examples/
#     INPUT/
#       DATA/
#         MaizeGDD.CRO or another AquaCrop-compatible .CRO file
#         RCP4-5.CO2 or another AquaCrop-compatible .CO2 file
#         *.SOL
#       climate/
#         {location_index}_tmmn.npy
#         {location_index}_tmmx.npy
#         {location_index}_pr.npy
#         {location_index}_pet.npy
#       soil_inputs.csv
#       crop_calendar.csv
#       management/
#         irrigation_methods.csv
#       fertility/
#         df_Fert_US.csv
#     OUTPUT/
#       Final_yield.csv
#
# Optional input files:
#   INPUT/customized_parameters.csv
#   INPUT/AquaCrop_Par_list.csv
PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_ROOT = PROJECT_ROOT / "INPUT"
OUTPUT_ROOT = PROJECT_ROOT / "OUTPUT"
INPUT_PATHS = AquaCropInputPaths.from_input_root(INPUT_ROOT)


# Climate input format, stored under INPUT_ROOT / "climate":
#   {location_index}_tmmn.npy
#   {location_index}_tmmx.npy
#   {location_index}_pr.npy
#   {location_index}_pet.npy
#
# Example:
#   17075_tmmn.npy
#   17075_tmmx.npy
#   17075_pr.npy
#   17075_pet.npy
CLIMATE_INPUT_FORMAT = "{location_index}_{variable}.npy"

# First calendar year represented by the climate arrays. For example, if
# 17075_tmmn.npy row 0 is 1979, set CLIMATE_START_YEAR = 1979. Climate arrays
# must be continuous from this year through at least END_YEAR + 1 because the
# model reads the next year's temperature when calculating GDD.
CLIMATE_START_YEAR = 1979


# Required crop calendar CSV columns:
#   location_index, planting_date, harvest_date
#
# planting_date and harvest_date must be day-of-year (DOY) integers.
# This file is used only when planting_date/harvest_date are not provided
# directly to run_aquacrop_simulation().
CROP_CALENDAR_CSV = INPUT_PATHS.crop_calendar_csv


# Optional location-specific irrigation method CSV columns:
#   location_index, irrigation_method
#
# Used when MANAGEMENT_CONFIG["irrigation_method"] is None.
IRRIGATION_METHOD_CSV = INPUT_ROOT / "management" / "irrigation_methods.csv"


# Required soil input CSV columns:
#   location_index, depth, sand, silt, clay
#
# depth is the bottom depth of each soil layer in cm. For example, depths
# 10, 30, 50, 60, 100 represent layers 0-10, 10-30, 30-50, 50-60,
# and 60-100 cm. Depth values must be strictly increasing within each
# location_index. If the AquaCrop profile extends below the deepest provided
# depth, the pipeline uses the deepest provided layer for deeper compartments.
SOIL_INPUT_CSV = INPUT_PATHS.soil_input_csv


# Crop parameter file under INPUT_ROOT / "DATA".
# To simulate a different crop, place the AquaCrop-compatible .CRO file under
# INPUT/DATA and change this file name, for example "WheatGDD.CRO".
CROP_FILE_NAME = "MaizeGDD.CRO"


# Atmospheric CO2 file under INPUT_ROOT / "DATA".
# Users may select one of the AquaCrop-provided scenario files or provide their
# own .CO2 file with the same format.
CO2_FILE_NAME = "RCP4-5.CO2"


# Parameter input:
# - "default": use official AquaCrop .CRO parameters.
# - "customized": start from .CRO and override selected values with
#   CUSTOMIZED_PARAMETERS.
PARAMETER_MODE = "default"
CUSTOMIZED_PARAMETERS = None


# Management config. Irrigation method follows AquaCrop coding:
#   0 = rainfed / no irrigation
#   4 = irrigation method used by the original manuscript script
# Set irrigation_method to None to read location-specific methods from
# IRRIGATION_METHOD_CSV.
MANAGEMENT_CONFIG = {
    "irrigation_method": 0,
    "fert_or_not": True,
    "fertility_rate": None,
}


# Standard AquaCrop-only output file. The output CSV columns are:
#   location_index, year, yield
FINAL_YIELD_CSV = OUTPUT_ROOT / "Final_yield.csv"
