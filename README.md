# Python AquaCrop Pipeline

This repository provides a Python AquaCrop simulation pipeline and a separate
calibration extension. The AquaCrop-only pipeline is designed as a point-based
simulation tool: a `location_index` can represent a county FIPS code, grid-cell
ID, field ID, or any other user-defined location key.

The calibration pipeline calls the AquaCrop-only simulation tool and changes
candidate crop parameter sets during optimization. Calibration does not modify
the default AquaCrop-only pipeline or the original `.CRO` parameter file.

The sensitivity-analysis pipeline also calls the AquaCrop-only simulation tool.
It can generate Sobol/Saltelli parameter samples and evaluate those samples with
Slurm array jobs.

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
parallel calibration. `matplotlib` is used to create calibration and
sensitivity-analysis plots. `SALib` is required for Sobol sensitivity-analysis
sample generation and analysis.

## Repository Structure

```text
AC_github/
  aquacrop_pipeline/        # AquaCrop-only simulation modules
  calibration_pipeline/     # SpotPy/SCE-UA calibration extension
  sensitivity_pipeline/     # Sobol sensitivity-analysis extension
  config/                   # User-editable simulation and calibration configs
  docs/                     # More detailed documentation
  INPUT/                    # User input files
  OUTPUT/                   # Simulation and calibration outputs
  run_single_location.py    # Example AquaCrop-only simulation runner
  run_calibration.py        # Calibration runner
  run_sensitivity.py        # Sobol sensitivity-analysis runner
  submit_SA.sh              # Slurm array template for sensitivity analysis
```

Run scripts from the project root:

```bash
cd /path/to/AC_github
```

## Input Folder Layout

Prepare inputs under `INPUT/`:

Official AquaCrop input files are already provided under `INPUT/DATA/`, so
users do not need to add those files again. If users want to use customized
AquaCrop inputs, such as a custom `.CRO`, `.CO2`, or `.SOL` file, place them in
`INPUT/DATA/` and update the corresponding config setting.

```text
INPUT/
  DATA/
    {CROP_FILE_NAME}
    {CO2_FILE_NAME}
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
  sensitivity/
    AquaCrop_SA_Par_list.csv
    sensitivity_locations.csv
```

Some files are optional depending on model settings:

| File | Required When |
| --- | --- |
| `INPUT/crop_calendar.csv` | Planting and harvest dates are not set directly in `run_single_location.py`. |
| `INPUT/management/irrigation_methods.csv` | `MANAGEMENT_CONFIG["irrigation_method"] = None`. |
| `INPUT/fertility/df_Fert_US.csv` | Fertility stress is enabled and no explicit fertilizer rate is provided. |
| `INPUT/calibration/*` | Calibration is run. |
| `INPUT/sensitivity/*` | Sobol sensitivity analysis is run. |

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

### Parameter Names

The pipeline uses the following names consistently in its model interfaces.
When preparing new calibration or sensitivity parameter tables, use the current
names in `Par` and retain the corresponding `crop_para_index` and numeric bounds.
This naming update does not change equations, units, defaults, or `.CRO` indices.

| Previous Name | Current Name |
| --- | --- |
| `SxTopQ` | `SmaxTopQuarter` |
| `SxBotQ` | `SmaxBotQuarter` |
| `n_root` | `RootShape` |
| `f_age` | `KcDecline` |
| `GDD_up` | `GDtranspLow` |
| `Aer` | `AnaeroPoint` |
| `TempRange` | `PollinationTempRange` |

`fExcess` is unchanged. `RootShape` retains the `.CRO` scale (for example, 13,
not 1.3). `KcDecline` remains the daily decline parameter, not the cumulative
decline parameter used in newer AquaCrop versions. `PollinationTempRange` is
the pollination temperature-stress interval in degrees Celsius, with a default
of 5; it is a program setting, not a `.CRO` entry. Historical result tables can
retain their original column names; plotting labels can be mapped separately.

## CO2 Input

The atmospheric CO2 file is selected in the relevant config file:

```python
CO2_FILE_NAME = "RCP4-5.CO2"
```

Place the selected file under `INPUT/DATA/`. The AquaCrop DATA folder bundled
with this project includes these CO2 files:

| File | Years Covered In File | Description |
| --- | --- | --- |
| `GlobalAverage.CO2` | 1980-2007 | Global average marine boundary layer observations |
| `IPCC-BERN_A1B.CO2` | 1959-2100 | Mauna Loa observations and IPCC A1B projection |
| `RCP2-6.CO2` | 1902-2100 | IPCC RCP 2.6 |
| `RCP4-5.CO2` | 1902-2100 | IPCC RCP 4.5 |
| `RCP6-0.CO2` | 1902-2100 | IPCC RCP 6.0 |
| `RCP8-5.CO2` | 1902-2100 | IPCC RCP 8.5 |
| `SSP1_1.9.CO2` | 1902-2100 | SSP1-1.9 |
| `SSP1_2.6.CO2` | 1902-2100 | SSP1-2.6 |
| `SSP2_4.5.CO2` | 1902-2100 | SSP2-4.5 |
| `SSP3_7.0.CO2` | 1902-2100 | SSP3-7.0 |
| `SSP5_8.5.CO2` | 1902-2100 | SSP5-8.5 |

Users can provide their own `.CO2` file. The required format is three header
lines followed by two whitespace-separated columns:

```text
Any descriptive title
Year     CO2 (ppm by volume)
============================
2000  369.40
2001  371.07
2002  373.17
```

The pipeline reads CO2 by exact simulation year. The selected file must contain
one row for every simulated year; otherwise the run raises a missing CO2 value
error. Some AquaCrop-provided future scenario files use wider intervals in the
future portion, so check that the years needed by a future simulation are
present.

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

Each climate file should be a two-dimensional array with rows ordered by year
and columns ordered by day of year. Set the first year represented by row 0 in
the relevant config file:

```python
CLIMATE_START_YEAR = 1979
```

Climate arrays must be continuous. If `START_YEAR = 2000` and
`CLIMATE_START_YEAR = 1979`, the model reads row `2000 - 1979` for year 2000.
The arrays must extend through at least `END_YEAR + 1` because GDD calculation
uses the next year's temperature data.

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

Simulation inputs used by calibration, including crop file, CO2 file, climate
start year, soil/calendar paths, irrigation, and fertility settings, are still
defined only in:

```text
config/aquacrop_input_config.py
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

In these commands, `--repetitions 15000` is the maximum number of SCE-UA
candidate parameter sets/model evaluations, and `--ngs 50` is the number of
SCE-UA complexes used for the global search. Users can change both values:
larger values usually improve search coverage but increase runtime, especially
because each candidate parameter set calls the AquaCrop simulation pipeline.

## Run Sobol Sensitivity Analysis

Sensitivity settings are defined in:

```text
config/aquacrop_sensitivity_config.py
```

Simulation inputs used by sensitivity analysis are still defined only in:

```text
config/aquacrop_input_config.py
```

Sensitivity input files are placed under:

```text
INPUT/sensitivity/
```

Required files:

```text
INPUT/sensitivity/AquaCrop_SA_Par_list.csv
INPUT/sensitivity/sensitivity_locations.csv
```

`AquaCrop_SA_Par_list.csv` uses the same parameter range rules as calibration:

```text
Par,crop_para_index,default,range,lo_bound,up_bound,abs_lo_bound,abs_up_bound
```

Generate Sobol/Saltelli samples:

```bash
python run_sensitivity.py generate
```

This writes:

```text
OUTPUT/sensitivity/SA_{SA_Job_Name}_Par_Sample.npy
```

The command prints the recommended Slurm array range. Edit `submit_SA.sh`, set
`#SBATCH --array=1-N`, update the project path, and submit:

```bash
sbatch submit_SA.sh
```

Each Slurm array task evaluates one chunk:

```bash
python -u run_sensitivity.py evaluate --trial-id "${SLURM_ARRAY_TASK_ID}"
```

After all array jobs finish, merge outputs:

```bash
python run_sensitivity.py merge
```

Then calculate Sobol sensitivity indices:

```bash
python run_sensitivity.py analyze
```

The analysis command checks trial output completeness before calculating
indices. If merged outputs already exist, it uses them directly; otherwise, it
merges trial outputs first.

## Outputs

AquaCrop-only simulation output:

```text
OUTPUT/Final_yield.csv
```

Calibration outputs:

```text
OUTPUT/calibration/{Calibration_Job_Name}.csv
OUTPUT/calibration/{Calibration_Job_Name}_objective_trace.png
OUTPUT/calibration/{Calibration_Job_Name}_best_simulation.png
OUTPUT/calibration/calibration_failures.jsonl
```

Sensitivity-analysis outputs:

```text
OUTPUT/sensitivity/SA_{SA_Job_Name}_Par_Sample.npy
OUTPUT/sensitivity/SA_{SA_Job_Name}_trial_{trial_id}_outputs.npz
OUTPUT/sensitivity/SA_{SA_Job_Name}_trial_{trial_id}_partial.pkl
OUTPUT/sensitivity/SA_{SA_Job_Name}_trial_{trial_id}_errors.jsonl
OUTPUT/sensitivity/SA_{SA_Job_Name}_All_Outputs.npz
OUTPUT/sensitivity/SA_{SA_Job_Name}_All_Outputs.csv
OUTPUT/sensitivity/SA_{SA_Job_Name}_Sobol_Indices.csv
OUTPUT/sensitivity/SA_{SA_Job_Name}_Sobol_S1_ST.png
```

`trial_id` is zero-padded to three digits in the actual file names, such as
`001`, `002`, and `003`.

`Calibration_Job_Name` is defined in:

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
| `docs/run_sensitivity.md` | Sobol sensitivity-analysis instructions |
