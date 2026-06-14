# AquaCrop-Only User Guide

This guide explains how to run the standalone Python AquaCrop simulation
pipeline. The AquaCrop-only pipeline is a point-based simulation tool: a
`location_index` can represent a county FIPS code, a grid-cell ID, a field ID,
or any other user-defined location key.

Calibration is intentionally separate. The simulation pipeline can run with the
official AquaCrop `.CRO` crop parameters by default, and calibration tools can
later call this same simulation function with customized parameter sets.

## Project Layout

Place scripts, inputs, and outputs under one project folder:

```text
AC_github/
  aquacrop_pipeline/
  config/
  docs/
  examples/
  tests/
  INPUT/
  OUTPUT/
  run_single_location.py
```

The default config assumes this layout:

```python
PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_ROOT = PROJECT_ROOT / "INPUT"
OUTPUT_ROOT = PROJECT_ROOT / "OUTPUT"
```

Therefore, when the project is copied to an HPC or another machine, users
usually only need to place input files under `INPUT/` and run from the project
root.

## Quick Start

1. Prepare the required input folders and files under `INPUT/`.
2. Edit user settings in `run_single_location.py`.
3. Edit project input and management settings in
   `config/aquacrop_input_config.py`.
4. Run:

```bash
python run_single_location.py
```

The standard output is:

```text
OUTPUT/Final_yield.csv
```

with columns:

```text
location_index,year,yield
```

## Required Input Layout

```text
INPUT/
  DATA/
    MaizeGDD.CRO or another AquaCrop-compatible .CRO file
    RCP4-5.CO2 or another AquaCrop-compatible .CO2 file
    *.SOL
  climate/
    {location_index}_tmmn.npy
    {location_index}_tmmx.npy
    {location_index}_pr.npy
    {location_index}_pet.npy
  soil_inputs.csv
  crop_calendar.csv
  management/
    irrigation_methods.csv
  fertility/
    df_Fert_US.csv
```

Some files are required only for specific settings. For example,
`crop_calendar.csv` is only needed when planting and harvest dates are not
passed directly, and `fertility/df_Fert_US.csv` is only needed when fertility
stress is enabled and no explicit fertilizer rate is provided.

## Climate Inputs

Climate inputs are currently read from `.npy` files. For each `location_index`,
place the daily arrays under `INPUT/climate/`:

```text
{location_index}_tmmn.npy
{location_index}_tmmx.npy
{location_index}_pr.npy
{location_index}_pet.npy
```

Example for `location_index = 56003`:

```text
INPUT/climate/56003_tmmn.npy
INPUT/climate/56003_tmmx.npy
INPUT/climate/56003_pr.npy
INPUT/climate/56003_pet.npy
```

The variable names follow the current pipeline convention:

| Variable | Meaning |
| --- | --- |
| `tmmn` | Daily minimum temperature |
| `tmmx` | Daily maximum temperature |
| `pr` | Daily precipitation |
| `pet` | Daily reference evapotranspiration |

Each climate file should be a two-dimensional array with rows ordered by year
and columns ordered by day of year. Set the first year represented by row 0 in
`config/aquacrop_input_config.py`:

```python
CLIMATE_START_YEAR = 1979
```

For example, if `CLIMATE_START_YEAR = 1979`, simulation year 2000 is read from
row `2000 - 1979`. Climate arrays must be continuous from
`CLIMATE_START_YEAR` through at least `END_YEAR + 1` because GDD calculation
uses the next year's temperature data.

## Soil Inputs

`INPUT/soil_inputs.csv` is required. It must contain:

```text
location_index,depth,sand,silt,clay
```

`depth` is the bottom depth of each soil layer in centimeters. For example,
depth values `10, 30, 50, 60, 100` mean:

```text
0-10 cm
10-30 cm
30-50 cm
50-60 cm
60-100 cm
```

Example:

```csv
location_index,depth,sand,silt,clay
56003,10,54.23232616,28.58417271,14.36508759
56003,30,51.99553292,28.24871261,16.02011434
56003,50,51.93407755,27.60528826,17.61776613
56003,60,51.6674903,26.6818591,18.16834135
56003,100,53.66476053,26.16804894,16.82095647
```

Depth values must be strictly increasing within each location. If the AquaCrop
soil profile extends below the deepest provided soil layer, the pipeline uses
the deepest provided layer for deeper compartments.

## Crop Calendar

Users can provide planting and harvest dates in two ways.

### Option 1: Set Dates Directly

In `run_single_location.py`:

```python
PLANTING_DATE = 120
HARVEST_DATE = 280
```

These values are day-of-year integers. If both are set, the crop calendar CSV is
not used for that run.

### Option 2: Use Location-Specific Crop Calendar

Set:

```python
PLANTING_DATE = None
HARVEST_DATE = None
```

Then provide `INPUT/crop_calendar.csv`:

```text
location_index,planting_date,harvest_date
```

Example:

```csv
location_index,planting_date,harvest_date
56003,124,285
17075,116,276
```

Dates must be day-of-year values.

## Crop Parameters

By default, the pipeline reads official AquaCrop crop parameters from:

```text
INPUT/DATA/MaizeGDD.CRO
```

In `config/aquacrop_input_config.py`:

```python
CROP_FILE_NAME = "MaizeGDD.CRO"
PARAMETER_MODE = "default"
CUSTOMIZED_PARAMETERS = None
```

This is the recommended setting for a clean AquaCrop-only simulation.

To simulate another crop, place the AquaCrop-compatible `.CRO` file under
`INPUT/DATA/` and change only `CROP_FILE_NAME`:

```python
CROP_FILE_NAME = "WheatGDD.CRO"
```

The pipeline does not automatically infer crop calendar or management settings
from the crop file. Users should provide crop-appropriate planting dates,
harvest dates, irrigation settings, fertility settings, and input climate/soil
data.

Customized parameters are optional. When used, the simulation starts from the
`.CRO` file and overrides only the selected parameter values:

```python
PARAMETER_MODE = "customized"
CUSTOMIZED_PARAMETERS = {
    "WP": 33.7,
    "HIo": 0.48,
}
```

The calibration pipeline should generate customized parameter sets at runtime.
It should not modify the default `.CRO` file or permanently change the
AquaCrop-only pipeline.

## CO2 Input

The CO2 table is selected in `config/aquacrop_input_config.py`:

```python
CO2_FILE_NAME = "RCP4-5.CO2"
```

The selected file must be placed under `INPUT/DATA/`. The AquaCrop DATA folder
bundled with this project includes:

```text
GlobalAverage.CO2
IPCC-BERN_A1B.CO2
RCP2-6.CO2
RCP4-5.CO2
RCP6-0.CO2
RCP8-5.CO2
SSP1_1.9.CO2
SSP1_2.6.CO2
SSP2_4.5.CO2
SSP3_7.0.CO2
SSP5_8.5.CO2
```

Users can provide their own `.CO2` file if it follows the AquaCrop format:

```text
Any descriptive title
Year     CO2 (ppm by volume)
============================
2000  369.40
2001  371.07
2002  373.17
```

The pipeline skips the first three header lines and then reads the first column
as year and the second column as CO2 concentration in ppm. The selected file
must contain one row for every simulated year; the current pipeline does not
interpolate missing CO2 years.

## Irrigation Method

The pipeline uses the AquaCrop irrigation method code directly. For example:

```python
MANAGEMENT_CONFIG = {
    "irrigation_method": 0,
    "fert_or_not": True,
    "fertility_rate": None,
}
```

Common settings are:

| Value | Meaning |
| --- | --- |
| `0` | No irrigation / rainfed |
| `4` | Irrigation method used by the original manuscript script |

To use one irrigation method for the whole run, set
`MANAGEMENT_CONFIG["irrigation_method"]` to an integer.

To use location-specific irrigation methods, set:

```python
MANAGEMENT_CONFIG["irrigation_method"] = None
```

Then provide:

```text
INPUT/management/irrigation_methods.csv
```

with columns:

```text
location_index,irrigation_method
```

Example:

```csv
location_index,irrigation_method
56003,4
17075,0
```

## Fertility Stress

Fertility stress is controlled in `config/aquacrop_input_config.py`:

```python
MANAGEMENT_CONFIG = {
    "irrigation_method": 0,
    "fert_or_not": True,
    "fertility_rate": None,
}
```

To disable fertility stress:

```python
MANAGEMENT_CONFIG["fert_or_not"] = False
```

When fertility stress is disabled, `INPUT/fertility/df_Fert_US.csv` is not
needed.

To use one explicit fertilizer rate:

```python
MANAGEMENT_CONFIG["fert_or_not"] = True
MANAGEMENT_CONFIG["fertility_rate"] = 180.0
```

To read fertilizer rate from the fertility input file, keep:

```python
MANAGEMENT_CONFIG["fert_or_not"] = True
MANAGEMENT_CONFIG["fertility_rate"] = None
```

and provide:

```text
INPUT/fertility/df_Fert_US.csv
```

The current helper reads fertilizer rate by state name from this file.

## Running One Location

Edit the top of `run_single_location.py`:

```python
LOCATION_INDEX = "56003"
START_YEAR = 2000
END_YEAR = 2024
PLANTING_DATE = None
HARVEST_DATE = None
```

Then run from the project root:

```bash
python run_single_location.py
```

The script will:

1. Load paths and management settings from `config/aquacrop_input_config.py`.
2. Load `.CRO` crop parameters from `INPUT/DATA/`.
3. Load soil inputs for the selected `location_index`.
4. Resolve planting and harvest dates.
5. Resolve irrigation method and fertility rate.
6. Run `run_aquacrop_simulation()`.
7. Write `OUTPUT/Final_yield.csv`.

## Python API

Advanced users can call the simulation directly:

```python
from config import aquacrop_input_config as input_config
from aquacrop_pipeline import run_aquacrop_simulation
from aquacrop_pipeline.inputs import load_crop_parameters

paths = input_config.INPUT_PATHS
crop_para = load_crop_parameters(paths, crop_file_name=input_config.CROP_FILE_NAME)

yearly_yield = run_aquacrop_simulation(
    location_index="56003",
    irrigation_method=0,
    start_year=2000,
    end_year=2024,
    planting_date=124,
    harvest_date=285,
    sand_perc=sand_array,
    clay_perc=clay_array,
    silt_perc=silt_array,
    soil_depth_bounds=soil_depth_bounds,
    Fert_rate=None,
    Fert_or_not=False,
    input_config=input_config,
    crop_para=crop_para,
    parameter_mode="default",
    customized_parameters=None,
    climate_start_year=input_config.CLIMATE_START_YEAR,
    co2_file_name=input_config.CO2_FILE_NAME,
)
```

The return value is a yearly yield array ordered from `start_year` to
`end_year`.

## Output

The standard single-location runner writes:

```text
OUTPUT/Final_yield.csv
```

with columns:

```text
location_index,year,yield
```

Example:

```csv
location_index,year,yield
56003,2000,8.12
56003,2001,7.94
```

## Common Errors

### `ModuleNotFoundError: No module named 'config'`

Run `run_single_location.py` from the project root:

```bash
cd /path/to/AC_github
python run_single_location.py
```

The default runner expects `config/`, `aquacrop_pipeline/`, `INPUT/`, and
`OUTPUT/` to be side by side under the project root.

### Missing fertility input

If the model reports that `INPUT/fertility/df_Fert_US.csv` is missing, either
provide the file or disable fertility stress:

```python
MANAGEMENT_CONFIG["fert_or_not"] = False
```

### Missing crop calendar row

If `PLANTING_DATE` and `HARVEST_DATE` are both `None`, the selected
`location_index` must exist in `INPUT/crop_calendar.csv`.

### Missing irrigation method row

If `MANAGEMENT_CONFIG["irrigation_method"]` is `None`, the selected
`location_index` must exist in `INPUT/management/irrigation_methods.csv`.

### Soil depth error

Soil depth values must be positive and strictly increasing for each
`location_index`. They represent layer bottom depths in centimeters, not depth
ranges.

### Climate year range error

Set `CLIMATE_START_YEAR` to the first year represented by row 0 of the climate
arrays. The climate arrays must be continuous and must include at least one year
after the last simulated year.
