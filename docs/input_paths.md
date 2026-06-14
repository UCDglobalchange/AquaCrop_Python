# AquaCrop Project Folders

The AquaCrop-only pipeline expects the project folder to contain scripts,
inputs, and outputs side by side:

```text
/path/to/AC_github/
  aquacrop_pipeline/
  config/
  examples/
  docs/
  tests/
  INPUT/
  OUTPUT/
```

By default, `config/aquacrop_input_config.py` derives paths from the project
folder:

```python
PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_ROOT = PROJECT_ROOT / "INPUT"
OUTPUT_ROOT = PROJECT_ROOT / "OUTPUT"
INPUT_PATHS = AquaCropInputPaths.from_input_root(INPUT_ROOT)
FINAL_YIELD_CSV = OUTPUT_ROOT / "Final_yield.csv"
```

Set `CLIMATE_START_YEAR` in `config/aquacrop_input_config.py` to the first
calendar year represented by row 0 of every climate `.npy` array. Climate files
must be continuous through at least the final simulated year plus one.

## Required INPUT Layout

| Path | Purpose |
| --- | --- |
| `INPUT/DATA/{CROP_FILE_NAME}` | AquaCrop-compatible crop parameter file selected in config. |
| `INPUT/DATA/{CO2_FILE_NAME}` | Atmospheric CO2 input table selected in config. |
| `INPUT/DATA/*.SOL` | AquaCrop soil texture files selected from user soil inputs. |
| `INPUT/climate/{location_index}_tmmn.npy` | Daily minimum temperature array. |
| `INPUT/climate/{location_index}_tmmx.npy` | Daily maximum temperature array. |
| `INPUT/climate/{location_index}_pr.npy` | Daily precipitation array. |
| `INPUT/climate/{location_index}_pet.npy` | Daily reference ET array. |
| `INPUT/soil_inputs.csv` | Required soil input table with `location_index, depth, sand, silt, clay`. |
| `INPUT/crop_calendar.csv` | Required only when planting/harvest dates are not passed directly. |
| `INPUT/management/irrigation_methods.csv` | Required when irrigation method is read by location. |
| `INPUT/fertility/df_Fert_US.csv` | Required only when fertilizer rate is not passed directly. |
| `INPUT/calibration/AquaCrop_Par_list.csv` | Required only for calibration runs. |
| `INPUT/calibration/calibration_locations.csv` | Required only for calibration runs. |
| `INPUT/calibration/observed_yield.csv` | Required only for calibration runs. |
| `INPUT/sensitivity/AquaCrop_SA_Par_list.csv` | Required only for sensitivity-analysis runs. |
| `INPUT/sensitivity/sensitivity_locations.csv` | Required only for sensitivity-analysis runs. |

Optional parameter-extension files can also live under `INPUT/`:

```text
INPUT/customized_parameters.csv
INPUT/AquaCrop_Par_list.csv
```

`CO2_FILE_NAME` points to a `.CO2` file under `INPUT/DATA/`. A custom CO2 file
must contain three header lines followed by whitespace-separated `year` and
`CO2 ppm` columns. The file must include every simulated year.

## OUTPUT Layout

The standard AquaCrop-only result is written to:

```text
OUTPUT/Final_yield.csv
```

with columns:

```text
location_index, year, yield
```

## Loader Entry Points

The main script should call these input loaders instead of reading files directly:

- `load_crop_parameters`
- `load_calibration_table`
- `load_location_metadata`
- `load_fertility_rates`
- `load_state_yield_csv`
- `load_location_climate_arrays`
- `load_co2_table` and `get_year_co2`
- `load_soil_rew_cn`
- `load_soil_hydraulic_properties`

This keeps file paths and file-reading details in one place while preserving the
existing AquaCrop calculation order.
