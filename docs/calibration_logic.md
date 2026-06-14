# Calibration Pipeline Logic

This document summarizes the calibration logic from the original monolithic
SpotPy script and maps it to a cleaner extension around the AquaCrop-only
pipeline.

## Goal

The AquaCrop-only pipeline should remain a simulation tool. It reads inputs,
accepts default or customized crop parameters, runs one location, and returns
yearly yield.

The calibration pipeline should be an extension. It generates candidate crop
parameter sets, calls the AquaCrop-only pipeline, compares simulated yield with
observed yield, and writes calibration outputs.

## Original Script Responsibilities

The original script combines these responsibilities in one file:

1. Read `AquaCrop_Par_list.csv`.
2. Select rows where `Calibration == Y`.
3. Build parameter bounds for SpotPy:
   - start with `default * 0.7` and `default * 1.3`
   - merge with `lo_bound` and `up_bound`
   - clip with `abs_lo_bound` and `abs_up_bound`
   - apply manual range overrides for selected parameters
4. Attach each calibrated parameter to `spot_setup_AquaCrop` as a SpotPy
   `Uniform(low, high, optguess=default)` distribution.
5. Load calibration locations.
6. Load observed county yield and convert units from bu/acre to t/ha with
   `Value * 62.77 / 1000`.
7. For each candidate parameter vector `x`, run AquaCrop for all calibration
   locations.
8. Drop the first simulated year for each location before objective evaluation.
9. Compare all simulated and observed yields with county mean NRMSE.
10. Run SCE-UA with SpotPy and write SpotPy output files.

## Current AquaCrop-Only Connection Point

The current simulation entry point already supports customized crop parameters:

```python
run_aquacrop_simulation(
    location_index=...,
    irrigation_method=...,
    start_year=...,
    end_year=...,
    planting_date=...,
    harvest_date=...,
    sand_perc=...,
    clay_perc=...,
    silt_perc=...,
    soil_depth_bounds=...,
    Fert_rate=...,
    Fert_or_not=...,
    input_paths=...,
    crop_para=...,
    parameter_mode="customized",
    customized_parameters={...},
)
```

This is the boundary the calibration extension should use. Calibration should
not edit `.CRO` files and should not modify AquaCrop-only defaults.

## Recommended Calibration Extension Structure

```text
calibration_pipeline/
  __init__.py
  config.py
  parameter_space.py
  observations.py
  location_inputs.py
  runner.py
  objective.py
  spotpy_setup.py
  outputs.py
```

### `config.py`

Stores user-facing calibration settings:

- calibration location list
- start/end year source
- irrigation method source
- parameter table path
- observed yield input path
- fertilizer settings
- SpotPy algorithm settings
- output folder

### `parameter_space.py`

Reads `AquaCrop_Par_list.csv` and returns ordered calibration specs:

```python
[
    {"par": "GDDays_ToSenescence", "crop_para_index": 69, "low": ..., "high": ..., "default": ...},
    ...
]
```

The new calibration extension uses a simpler user-facing table than the
original script. The file is stored at:

```text
INPUT/calibration/AquaCrop_Par_list.csv
```

Only parameters listed in this file are calibrated. There is no `Calibration`
column because every row is part of the calibration parameter space.

Required columns:

```text
Par, crop_para_index, default
```

Optional columns:

```text
range, lo_bound, up_bound, abs_lo_bound, abs_up_bound
```

`crop_para_index` is the position in the `.CRO` array after it is read into
`crop_para`. This allows users to calibrate any crop parameter loaded from the
official `.CRO` file, not only the named parameters exposed by
`customized_parameters`.

`range` is a row-specific default range fraction. For example, `range=0.2`
means `default * (1 - 0.2)` to `default * (1 + 0.2)`. If `range` is blank, the
pipeline uses the calibration config's `default_range_fraction`.

The final bounds are calculated as:

```text
base_low = default * (1 - range)
base_high = default * (1 + range)
range_low = min(base_low, lo_bound)       if lo_bound is provided
range_high = max(base_high, up_bound)     if up_bound is provided
final_low = max(range_low, abs_lo_bound)  if abs_lo_bound is provided
final_high = min(range_high, abs_up_bound) if abs_up_bound is provided
```

The loader validates that `Par` and `crop_para_index` are not duplicated, that
`crop_para_index` is inside the loaded `crop_para` array, and warns if the CSV
`default` differs from `crop_para[crop_para_index]`.

### `observations.py`

Loads observed yield for calibration locations.

The calibration pipeline uses a normalized observation table so users can
provide any observation source, not only the original USDA county-yield files.
The required CSV format is:

```text
location_index, year, observed_yield
```

`observed_yield` must already be in the same unit as AquaCrop simulation output
(`t/ha` for the current pipeline). Any source-specific preprocessing, such as
USDA bu/acre to t/ha conversion, should happen before this file is passed to
the calibration pipeline.

### `location_inputs.py`

Builds the AquaCrop simulation inputs for each calibration location using the
same user-facing loaders as the AquaCrop-only pipeline:

- soil: `get_location_soil_inputs`
- crop calendar: `get_location_crop_calendar`
- fertility: `get_location_fertility_rate` or explicit value
- crop parameters: `load_crop_parameters`

The required calibration location CSV columns are:

```text
location_index, start_year, end_year
```

Planting and harvest dates are not defined in `calibration_locations.csv`. They
are always read from the AquaCrop-only `crop_calendar.csv`.

Irrigation method is not defined in `calibration_locations.csv`. It is read from
the location-specific management input:

```text
INPUT/management/irrigation_methods.csv
```

with columns:

```text
location_index, irrigation_method
```

The output is a list of simulation jobs, one per location. Each job contains:

```text
location_index, irrigation_method, start_year, end_year,
planting_date, harvest_date, sand_perc, clay_perc, silt_perc,
soil_depth_bounds, Fert_rate, Fert_or_not
```

Soil inputs use the AquaCrop-only `soil_inputs.csv` format:

```text
location_index, depth, sand, silt, clay
```

When fertilizer is disabled, jobs use `Fert_or_not=False` and `Fert_rate=None`.
When fertilizer is enabled, the rate can be explicit or looked up from the
fertility table.

### `runner.py`

Runs one parameter set across all calibration locations:

1. Convert SpotPy vector `x` to a calibrated `crop_para` copy:

   ```python
   calibrated_crop_para = crop_para.copy()
   calibrated_crop_para[69] = x[0]
   calibrated_crop_para[48] = x[1]
   ```

2. Call `run_aquacrop_simulation(..., crop_para=calibrated_crop_para,
   parameter_mode="default")`.
3. Drop the first simulated year for each location only when
   `DROP_FIRST_SIMULATION_YEAR=True`.
4. Return one combined simulation table:

   ```text
   location_index, year, simulated_yield
   ```

This module should catch location-level failures and return a penalty only at
the SpotPy boundary, not inside the AquaCrop-only model.

### `objective.py`

Provides built-in objective functions and a common objective-function interface.

The default objective is location mean NRMSE:

```python
RMSE_i = sqrt(mean((sim_i - obs_i)^2))
NRMSE_i = RMSE_i / mean(obs_i)
objective = mean(NRMSE_i)
```

Each location contributes equally regardless of number of years or yield
magnitude.

Built-in objectives:

```text
location_mean_nrmse
location_mean_rmse
global_rmse
global_nrmse
```

Users can provide their own objective function in calibration config:

```python
from calibration_pipeline.objective import location_mean_nrmse

OBJECTIVE_FUNCTION = location_mean_nrmse
```

or:

```python
from my_objectives import weighted_rmse

OBJECTIVE_FUNCTION = weighted_rmse
```

Custom objective functions must accept:

```python
def weighted_rmse(observed, simulated):
    ...
```

where `observed` has:

```text
location_index, year, observed_yield
```

and `simulated` has:

```text
location_index, year, simulated_yield
```

The function can return either:

```python
return objective_value
```

or:

```python
return objective_value, diagnostics_dataframe
```

Only the scalar objective value is passed to SpotPy; diagnostics can be used by
future output helpers.

### `spotpy_setup.py`

Contains only SpotPy-specific glue:

- dynamic `Uniform` parameters from `parameter_space.py`
- `simulation(x)`
- `evaluation()`
- `objectivefunction(simulation, evaluation, params=None)`

This is the only module that should import SpotPy.

### `outputs.py`

Reads SpotPy's CSV database output and creates the two manuscript-style plots:

```text
SCEUA_AquaCrop_objective_trace.png
SCEUA_AquaCrop_best_simulation.png
```

The raw SpotPy CSV remains the calibration summary:

```text
SCEUA_AquaCrop.csv
```

## Important Behavior To Preserve

- Parameter vector order follows `INPUT/calibration/AquaCrop_Par_list.csv`.
- Every row in `AquaCrop_Par_list.csv` is calibrated.
- AquaCrop-only default parameters remain unchanged.
- Candidate parameters are applied to a copy of `crop_para` using
  `crop_para_index`.
- Dropping the first simulated year is controlled by calibration config.
- Mean NRMSE is computed by location, then averaged.
- Failed simulations return a large penalty to keep MPI/SpotPy alive.

## Design Questions To Confirm

1. Should fertilizer always be enabled during calibration, matching the old
   script, or should calibration follow a calibration-specific management
   config?
2. Should the initial calibration implementation support only SpotPy SCE-UA, or
   should the runner also expose a simple manual parameter-set evaluation mode?
