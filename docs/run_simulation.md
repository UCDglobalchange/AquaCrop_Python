# Run A Single Location Simulation

The standalone simulation entry point is:

```python
from aquacrop_pipeline import run_aquacrop_simulation
```

It uses official AquaCrop `.CRO` parameters by default. Customized parameters are
optional and should be passed only when a user wants to override selected `.CRO`
values.

## Example

```bash
python run_single_location.py
```

Edit the user inputs at the top of `run_single_location.py`:

```python
LOCATION_INDEX = "17075"
START_YEAR = 2000
END_YEAR = 2024
PLANTING_DATE = None
HARVEST_DATE = None
```

Edit the project input/output settings and management settings in
`config/aquacrop_input_config.py`.

Set the crop and CO2 input files there as well:

```python
CROP_FILE_NAME = "MaizeGDD.CRO"
CO2_FILE_NAME = "RCP4-5.CO2"
```

## Required Location Inputs

Climate files are currently `.npy` only and must be named:

```text
INPUT/climate/{location_index}_tmmn.npy
INPUT/climate/{location_index}_tmmx.npy
INPUT/climate/{location_index}_pr.npy
INPUT/climate/{location_index}_pet.npy
```

Set `CLIMATE_START_YEAR` in `config/aquacrop_input_config.py` to the first year
represented by row 0 of these arrays. Climate data must be continuous through
at least `END_YEAR + 1`; for example, if row 0 is 1979 and the simulation year
is 2000, the model reads row `2000 - 1979`.

Crop calendar CSV must contain:

```text
location_index, planting_date, harvest_date
```

`planting_date` and `harvest_date` are day-of-year values. If `PLANTING_DATE`
and `HARVEST_DATE` are set in the example script, those values are used instead
of the crop calendar CSV.

Soil CSV must contain:

```text
location_index, depth, sand, silt, clay
```

`depth` is the bottom depth of each soil layer in centimeters. For example,
depths `10, 30, 50, 60, 100` represent layers `0-10`, `10-30`, `30-50`,
`50-60`, and `60-100 cm`:

```text
location_index,depth,sand,silt,clay
56003,10,54.2,28.6,14.4
56003,30,52.0,28.2,16.0
56003,50,51.9,27.6,17.6
56003,60,51.7,26.7,18.2
56003,100,53.7,26.2,16.8
```

If the AquaCrop soil profile extends below the deepest provided layer, the
pipeline uses the deepest provided soil layer for deeper compartments.

If `MANAGEMENT_CONFIG["irrigation_method"]` is `None`, irrigation methods are
read from:

```text
INPUT/management/irrigation_methods.csv
```

with columns:

```text
location_index,irrigation_method
56003,4
17075,0
```

All required input paths are derived from `PROJECT_ROOT/INPUT`, documented in
`docs/input_paths.md`.

The standard output is `OUTPUT/Final_yield.csv` with columns:

```text
location_index, year, yield
```
