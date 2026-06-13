# Python AquaCrop Pipeline

This repository provides a Python AquaCrop simulation pipeline and a separate
calibration extension. The AquaCrop-only pipeline is designed as a point-based
simulation tool: a `location_index` can represent a county FIPS code, grid-cell
ID, field ID, or any other user-defined location key.

The calibration pipeline calls the AquaCrop-only simulation tool and changes
candidate crop parameter sets during optimization. Calibration does not modify
the default AquaCrop-only pipeline or the original `.CRO` parameter file.

## Tested Environment

The pipeline has been tested on the following HPC Python environment:

| Package | Version |
| --- | --- |
| Python | 3.10.10 |
| numpy | 1.26.4 |
| pandas | 2.3.1 |
| spotpy | 1.6.2 |
| mpi4py | 4.0.1 |
| matplotlib | 3.10.1 |

`spotpy` is required only for calibration. `mpi4py` is required only for MPI
parallel calibration. `matplotlib` is used to create calibration plots.

## Repository Structure

```text
AC_github/
  aquacrop_pipeline/        # AquaCrop-only simulation modules
  calibration_pipeline/     # SpotPy/SCE-UA calibration extension
  config/                   # User-editable simulation and calibration configs
  docs/                     # More detailed documentation
  INPUT/                    # User input files
  OUTPUT/                   # Simulation and calibration outputs
  run_single_location.py    # Example AquaCrop-only simulation runner
  run_calibration.py        # Calibration runner
```

Run scripts from the project root:

```bash
cd /path/to/AC_github
```

## Input Folder Layout

Prepare inputs under `INPUT/`:

```text
INPUT/
  DATA/
    {CROP_FILE_NAME}
    RCP4-5.CO2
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
  calibration/
    AquaCrop_Par_list.csv
    calibration_locations.csv
    observed_yield.csv
```

Some files are optional depending on model settings:

| File | Required When |
| --- | --- |
| `INPUT/crop_calendar.csv` | Planting and harvest dates are not set directly in `run_single_location.py`. |
| `INPUT/management/irrigation_methods.csv` | `MANAGEMENT_CONFIG["irrigation_method"] = None`. |
| `INPUT/fertility/df_Fert_US.csv` | Fertility stress is enabled and no explicit fertilizer rate is provided. |
| `INPUT/calibration/*` | Calibration is run. |

## Crop Parameter File

The crop parameter file is selected in:

```text
config/aquacrop_input_config.py
```

Default setting:

```python
CROP_FILE_NAME = "MaizeGDD.CRO"
```

To simulate another crop, place an AquaCrop-compatible `.CRO` file under
`INPUT/DATA/` and change only the file name:

```python
CROP_FILE_NAME = "WheatGDD.CRO"
```

The pipeline does not infer crop calendar or management settings from the crop
file. Users should provide crop-appropriate planting dates, harvest dates,
irrigation settings, fertility settings, and climate/soil inputs.

## Climate Inputs

Climate files are currently `.npy` arrays under `INPUT/climate/`:

```text
{location_index}_tmmn.npy
{location_index}_tmmx.npy
{location_index}_pr.npy
{location_index}_pet.npy
```

For example:

```text
INPUT/climate/56003_tmmn.npy
INPUT/climate/56003_tmmx.npy
INPUT/climate/56003_pr.npy
INPUT/climate/56003_pet.npy
```

| Variable | Meaning |
| --- | --- |
| `tmmn` | Daily minimum temperature |
| `tmmx` | Daily maximum temperature |
| `pr` | Daily precipitation |
| `pet` | Daily reference evapotranspiration |

## Soil Input

`INPUT/soil_inputs.csv` must contain:

```text
location_index,depth,sand,silt,clay
```

`depth` is the bottom depth of each soil layer in centimeters. For example,
depth values `10, 30, 50, 60, 100` represent layers `0-10`, `10-30`,
`30-50`, `50-60`, and `60-100 cm`.

Example:

```csv
location_index,depth,sand,silt,clay
56003,10,54.23232616,28.58417271,14.36508759
56003,30,51.99553292,28.24871261,16.02011434
56003,50,51.93407755,27.60528826,17.61776613
56003,60,51.6674903,26.6818591,18.16834135
56003,100,53.66476053,26.16804894,16.82095647
```

Depth values must be strictly increasing within each `location_index`.

## Crop Calendar

If planting and harvest dates are not set directly in `run_single_location.py`,
provide:

```text
INPUT/crop_calendar.csv
```

Required columns:

```text
location_index,planting_date,harvest_date
```

Dates are day-of-year values.

Example:

```csv
location_index,planting_date,harvest_date
56003,124,285
17075,116,276
```

## Management Inputs

Irrigation method is set in:

```text
config/aquacrop_input_config.py
```

Example:

```python
MANAGEMENT_CONFIG = {
    "irrigation_method": 0,
    "fert_or_not": True,
    "fertility_rate": None,
}
```

Common irrigation settings:

| Value | Meaning |
| --- | --- |
| `0` | No irrigation / rainfed |
| `4` | Irrigation method used by the original manuscript script |

To use location-specific irrigation methods, set:

```python
MANAGEMENT_CONFIG["irrigation_method"] = None
```

and provide:

```text
INPUT/management/irrigation_methods.csv
```

with columns:

```text
location_index,irrigation_method
```

To disable fertility stress:

```python
MANAGEMENT_CONFIG["fert_or_not"] = False
```

When fertility stress is disabled, `INPUT/fertility/df_Fert_US.csv` is not
required.

## Run AquaCrop-Only Simulation

Edit:

```text
config/aquacrop_input_config.py
run_single_location.py
```

At the top of `run_single_location.py`, set:

```python
LOCATION_INDEX = "56003"
START_YEAR = 2000
END_YEAR = 2024
PLANTING_DATE = None
HARVEST_DATE = None
```

Run:

```bash
python run_single_location.py
```

The standard output file is:

```text
OUTPUT/Final_yield.csv
```

with columns:

```text
location_index,year,yield
```

## Run Calibration

Calibration settings are defined in:

```text
config/aquacrop_calibration_config.py
```

Calibration input files are placed under:

```text
INPUT/calibration/
```

Required files:

```text
INPUT/calibration/AquaCrop_Par_list.csv
INPUT/calibration/calibration_locations.csv
INPUT/calibration/observed_yield.csv
```

`AquaCrop_Par_list.csv` defines which crop parameters are calibrated:

```text
Par,crop_para_index,default,range,lo_bound,up_bound,abs_lo_bound,abs_up_bound
```

Minimum required columns:

```text
Par,crop_para_index,default
```

`calibration_locations.csv`:

```text
location_index,start_year,end_year
```

`observed_yield.csv`:

```text
location_index,year,observed_yield
```

Validate calibration inputs before running SCE-UA:

```bash
python run_calibration.py --dry-run
```

Run SCE-UA:

```bash
python run_calibration.py --repetitions 15000 --ngs 50
```

Run with MPI when `spotpy` and `mpi4py` are available:

```bash
python run_calibration.py --repetitions 15000 --ngs 50 --parallel mpi
```

## Outputs

AquaCrop-only simulation output:

```text
OUTPUT/Final_yield.csv
```

Calibration outputs:

```text
OUTPUT/{SPOTPY_DBNAME}.csv
OUTPUT/{SPOTPY_DBNAME}_objective_trace.png
OUTPUT/{SPOTPY_DBNAME}_best_simulation.png
OUTPUT/calibration_failures.jsonl
```

`SPOTPY_DBNAME` is defined in:

```text
config/aquacrop_calibration_config.py
```

## More Documentation

More detailed documentation is available in:

| Document | Purpose |
| --- | --- |
| `docs/aquacrop_only_user_guide.md` | Detailed AquaCrop-only simulation guide |
| `docs/input_paths.md` | Input folder and loader reference |
| `docs/run_simulation.md` | Short single-location simulation instructions |
| `docs/run_calibration.md` | Calibration runner instructions |
| `docs/calibration_logic.md` | Calibration design and implementation notes |

