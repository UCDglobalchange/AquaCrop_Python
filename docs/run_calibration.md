# Run Calibration

The calibration entry point is:

```bash
python run_calibration.py
```

Before running SCE-UA, validate all calibration inputs with:

```bash
python run_calibration.py --dry-run
```

Project-level calibration settings are defined in:

```text
config/aquacrop_calibration_config.py
```

Use this config file for calibration-only settings: first-year dropping,
default parameter range, objective function, calibration job name, and SpotPy
database format. Command-line options are reserved for run controls such as
dry-run, SCE-UA repetitions, `ngs`, database name, database format, and SpotPy
parallel mode.

All AquaCrop simulation settings are read from:

```text
config/aquacrop_input_config.py
```

This includes `INPUT_ROOT`, `OUTPUT_ROOT`, crop file, CO2 file, climate start
year, crop calendar, soil input, irrigation, and fertility settings. If
fertility is enabled there and no explicit rate is provided, the runner reads:

```text
INPUT/fertility/df_Fert_US.csv
```

## Required Calibration Inputs

Calibration-specific inputs live under:

```text
INPUT/calibration/
```

### `AquaCrop_Par_list.csv`

Only parameters listed in this file are calibrated.

```text
Par,crop_para_index,default,range,lo_bound,up_bound,abs_lo_bound,abs_up_bound
CCx,48,0.96,0.2,0.8,1.0,0.1,1.0
CGC,73,0.012,0.3,,,0.001,0.05
CDC,74,0.006,0.3,,,0.001,0.05
GDDays_ToSenescence,69,1200,0.25,900,1500,100,2500
```

Required columns:

```text
Par,crop_para_index,default
```

Optional columns:

```text
range,lo_bound,up_bound,abs_lo_bound,abs_up_bound
```

`crop_para_index` is the index in the `.CRO` array after the configured crop
file is loaded. `range` is the default fractional range around `default`; if
blank, the runner uses `--default-range-fraction`, which defaults to `0.3`.

### `calibration_locations.csv`

```text
location_index,start_year,end_year
56003,2000,2024
17075,2000,2024
```

Required columns:

```text
location_index,start_year,end_year
```

Planting and harvest dates are always read from the AquaCrop-only
`INPUT/crop_calendar.csv`.

Climate arrays and CO2 are read according to `config/aquacrop_input_config.py`.
The climate arrays must be continuous through at least the maximum `end_year`
plus one, and the selected CO2 file must include every simulated year used by
calibration.

Irrigation method follows `MANAGEMENT_CONFIG` in
`config/aquacrop_input_config.py`. If `MANAGEMENT_CONFIG["irrigation_method"]`
is `None`, irrigation method is read by location from:

```text
INPUT/management/irrigation_methods.csv
```

with columns:

```text
location_index,irrigation_method
56003,4
17075,0
```

### `observed_yield.csv`

```text
location_index,year,observed_yield
56003,2001,7.82
56003,2002,6.95
17075,2001,9.44
17075,2002,8.91
```

`observed_yield` must already use the same unit as simulation output.

## Common Commands

Validate inputs only:

```bash
python run_calibration.py --dry-run
```

Run SCE-UA with default settings:

```bash
python run_calibration.py
```

Set SpotPy SCE-UA controls:

```bash
python run_calibration.py --repetitions 15000 --ngs 50 --parallel mpi
```

Parameter meanings:

| Option | Meaning | Practical effect |
| --- | --- | --- |
| `--repetitions 15000` | Maximum number of SCE-UA candidate parameter sets/model evaluations. | Larger values give the optimizer more chances to search the parameter space, but runtime increases because every candidate calls AquaCrop. |
| `--ngs 50` | Number of SCE-UA complexes used for global search. | Larger values increase global exploration and can help higher-dimensional calibration problems, but also increase computation and coordination cost. |
| `--parallel mpi` | Use SpotPy's MPI parallel mode. | Use this only when launching the job with an MPI-capable environment such as `mpirun` or a Slurm MPI job. |

Users should adjust `--repetitions` and `--ngs` based on the number of
calibrated parameters, available compute resources, and desired search depth.

Set the calibration job name from the command line:

```bash
python run_calibration.py --calibration-job-name SCEUA_AquaCrop
```

## Outputs

The main calibration outputs are written under `OUTPUT/calibration/`, using
`OUTPUT_ROOT` from `config/aquacrop_input_config.py`:

```text
OUTPUT/calibration/{Calibration_Job_Name}.csv
OUTPUT/calibration/{Calibration_Job_Name}_objective_trace.png
OUTPUT/calibration/{Calibration_Job_Name}_best_simulation.png
OUTPUT/calibration/calibration_failures.jsonl
```

The CSV is SpotPy's database output and contains sampled parameter sets plus the
objective value. The two PNG files are generated after SCE-UA finishes on MPI
rank 0. `calibration_failures.jsonl` is written only when a sampled parameter
set fails; each line includes the parameter vector, MPI rank, error message, and
traceback.

## User Config

Edit:

```text
config/aquacrop_calibration_config.py
```

Important fields:

```python
DROP_FIRST_SIMULATION_YEAR = True
DEFAULT_RANGE_FRACTION = 0.3
OBJECTIVE_FUNCTION = location_mean_nrmse
Calibration_Job_Name = "SCEUA_AquaCrop"
SPOTPY_DBFORMAT = "csv"
```

To use a different AquaCrop input config file in a job script, set:

```bash
export AQUACROP_INPUT_CONFIG=/path/to/aquacrop_input_config.py
```

For a Slurm job that uses a different config file, set:

```bash
export AQUACROP_CALIBRATION_CONFIG=/path/to/aquacrop_calibration_config.py
```
