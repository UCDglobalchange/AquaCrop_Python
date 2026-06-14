# Run Sobol Sensitivity Analysis

The sensitivity-analysis pipeline is a separate extension that calls the
AquaCrop-only simulation pipeline. It has three main stages:

1. Generate Sobol/Saltelli parameter samples.
2. Evaluate those samples with Slurm array jobs.
3. Analyze Sobol first-order and total-order sensitivity indices.

## Required Package

Sample generation requires `SALib`:

```bash
python -c "import SALib; print(SALib.__version__)"
```

The evaluation stage does not call SALib directly; it reads the generated
sample file and runs AquaCrop.

## User Config

Edit:

```text
config/aquacrop_sensitivity_config.py
```

Important fields:

```python
SA_Job_Name = "Sobol_1"
SOBOL_BASE_SAMPLE_SIZE = 2048
SOBOL_CALC_SECOND_ORDER = True
SA_CHUNK_MULTIPLIER = 5
SAVE_EVERY = 10
DROP_FIRST_SIMULATION_YEAR = True
```

All AquaCrop simulation settings are read from:

```text
config/aquacrop_input_config.py
```

This includes `INPUT_ROOT`, `OUTPUT_ROOT`, crop file, CO2 file, climate start
year, crop calendar, soil input, irrigation, and fertility settings.

`SA_Job_Name` controls output file names. For example, `SA_Job_Name = "Sobol_1"` creates:

```text
OUTPUT/sensitivity/SA_Sobol_1_Par_Sample.npy
OUTPUT/sensitivity/SA_Sobol_1_trial_001_outputs.npz
```

## Input Files

Sensitivity inputs live under:

```text
INPUT/sensitivity/
```

### `AquaCrop_SA_Par_list.csv`

This file defines the parameters included in sensitivity analysis. It uses the
same columns and range rules as the calibration parameter list:

```text
Par,crop_para_index,default,range,lo_bound,up_bound,abs_lo_bound,abs_up_bound
```

Minimum required columns:

```text
Par,crop_para_index,default
```

The range rule is:

1. Build `default +/- range`.
2. Merge with `lo_bound` and `up_bound` if provided.
3. Clip with `abs_lo_bound` and `abs_up_bound` if provided.

If `range` is blank, `DEFAULT_RANGE_FRACTION` from the sensitivity config is
used.

### `sensitivity_locations.csv`

Required columns:

```text
location_index,start_year,end_year
```

Planting and harvest dates are read from the AquaCrop-only
`INPUT/crop_calendar.csv`. Soil inputs are read from `INPUT/soil_inputs.csv`.
Location-specific irrigation methods are read from
`INPUT/management/irrigation_methods.csv` when configured in
`config/aquacrop_input_config.py`.

Climate arrays and CO2 are read according to `config/aquacrop_input_config.py`.
The climate arrays must be continuous through at least the maximum `end_year`
plus one, and the selected CO2 file must include every simulated year used by
sensitivity analysis.

To use a different AquaCrop input config file in a job script, set:

```bash
export AQUACROP_INPUT_CONFIG=/path/to/aquacrop_input_config.py
```

## Generate Sobol Samples

Run from the project root:

```bash
python run_sensitivity.py generate
```

The command prints:

```text
total_samples
sample_file
chunk_size
suggested_slurm_array
```

The sample file is:

```text
OUTPUT/sensitivity/SA_{SA_Job_Name}_Par_Sample.npy
```

## Slurm Array Evaluation

After generating samples, edit:

```text
submit_SA.sh
```

Set:

```bash
#SBATCH --array=1-N
cd /path/to/AC_github
```

Use the `suggested_slurm_array` printed by the generation command. The chunk
size is aligned with complete Sobol/Saltelli groups:

```text
chunk_size = SA_CHUNK_MULTIPLIER * (2D + 2)
```

when `SOBOL_CALC_SECOND_ORDER = True`, where `D` is the number of parameters in
`AquaCrop_SA_Par_list.csv`.

Submit:

```bash
sbatch submit_SA.sh
```

Each Slurm array task runs:

```bash
python -u run_sensitivity.py evaluate --trial-id "${SLURM_ARRAY_TASK_ID}"
```

## Checkpointing and Failure Logging

Each array task writes:

```text
OUTPUT/sensitivity/SA_{SA_Job_Name}_trial_{trial_id}_partial.pkl
OUTPUT/sensitivity/SA_{SA_Job_Name}_trial_{trial_id}_errors.jsonl
OUTPUT/sensitivity/SA_{SA_Job_Name}_trial_{trial_id}_outputs.npz
```

`trial_id` is zero-padded to three digits in the actual file names, such as
`001`, `002`, and `003`.

The partial checkpoint allows a failed or timed-out job to resume the same
trial. When a sample fails, the runner logs the failure and fills that sample's
output row with `NaN` in the final trial output.

## Merge Outputs

After all array jobs finish, merge trial outputs:

```bash
python run_sensitivity.py merge
```

Merged outputs:

```text
OUTPUT/sensitivity/SA_{SA_Job_Name}_All_Outputs.npz
OUTPUT/sensitivity/SA_{SA_Job_Name}_All_Outputs.csv
```

## Analyze Sobol Indices

After all array jobs finish, run:

```bash
python run_sensitivity.py analyze
```

The analysis command first checks whether all trial outputs are complete. It
uses `SA_{SA_Job_Name}_Par_Sample.npy` and the configured chunk size to infer
which `sample_id` values should exist in each trial. If a trial output file or
sample is missing, the command raises an error that identifies the trial and
missing `sample_id`.

If merged outputs already exist, analysis uses them directly:

```text
OUTPUT/sensitivity/SA_{SA_Job_Name}_All_Outputs.npz
```

If merged outputs do not exist yet, the command merges trial outputs first.

Sobol analysis aggregates each sample's multi-output AquaCrop result into one
scalar by taking the mean across output columns:

```python
Y_scalar = nanmean(yield_, axis=1)
```

Then it writes:

```text
OUTPUT/sensitivity/SA_{SA_Job_Name}_Sobol_Indices.csv
OUTPUT/sensitivity/SA_{SA_Job_Name}_Sobol_S1_ST.png
```

The CSV columns are:

```text
parameter,S1,S1_conf,ST,ST_conf
```
