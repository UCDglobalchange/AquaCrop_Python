import argparse
import yaml
import numpy as np
import xarray as xr
import glob
from pathlib import Path
import pandas as pd

############
# PARSER
############
parser = argparse.ArgumentParser()
parser.add_argument("--config", required = True)
parser.add_argument("--model", required = True)
parser.add_argument("--scenario", required = True)
arguments = parser.parse_args()

with open(arguments.config) as config_file:
    config = yaml.safe_load(config_file)
model, scenario = arguments.model, arguments.scenario

climate_config = config["climate"]
climate_base_dir = Path(climate_config["base_dir"])

pipeline_input_dir = Path(config["repo_input"])
climate_output_dir = pipeline_input_dir / "climate"
climate_output_dir.mkdir(parents = True, exist_ok = True)

working_dir = Path(config["working_root"]) / f"{model}_{scenario}"
working_dir.mkdir(parents = True, exist_ok = True)

#############
# HELPERS
#############
def get_coord_names(ds):
    return ("latitude", "longitude") if "latitude" in ds.coords else ("lat", "lon")

def build_climate_file_path(var_source):
    relative = climate_config["file_pattern"].format(var = var_source, model = model, scenario = scenario)
    return climate_base_dir / relative

def convert_to_gregorian(arr):
    calendar_type = arr["time"].dt.calendar
    if calendar_type in ("360_day", "360"):
        converted = arr.convert_calendar("noleap", align_on = "year")
        converted = converted.interpolate_na(dim = "time")
        return converted
    return arr.convert_calendar("noleap")

def region_mask(lat, lon, region):
    box = region["bbox"]
    mask = ((lat >= box["lat"][0]) & (lat <= box["lat"][1]) & (lon >= box["lon"][0]) & (lon <= box["lon"][1]))
    shapefile = region.get("shapefile")

    if shapefile:
        try:
            import geopandas as gpd
            from shapely.geometry import Point
            polygon = gpd.read_file(shapefile).to_crs("EPSG:4326").union_all()
            valid = np.array([polygon.contains(Point(float(lon), float(lat))) for lat, lon in zip(lat, lon)])

            mask = mask & valid
        except ImportError:
            print("Bbox only, geopandas not available")

    return mask


#############
# CELL LIST
#############
planting_calendar = np.load(config["calendar"]["planting"])
harvest_calendar = np.load(config["calendar"]["harvest"])

all_latitudes = planting_calendar[:, 0]
all_longitudes = planting_calendar[:, 1]
planting_day_of_year = planting_calendar[:, 2]
harvest_day_of_year = harvest_calendar[:, 2]

cells_retain = region_mask(all_latitudes, all_longitudes, config["region"])
cells_retain = cells_retain & np.isfinite(planting_day_of_year) & np.isfinite(harvest_day_of_year)
kept_rows = np.where(cells_retain)[0]
kept_latitudes = all_latitudes[kept_rows]
kept_longitudes = all_longitudes[kept_rows]
location_ids = [str(int(row)) for row in kept_rows]
n_cells = len(kept_rows)

cell_latitude = xr.DataArray(kept_latitudes, dims = "cell")
cell_longitude = xr.DataArray(kept_longitudes, dims = "cell")

#For the launcher, create a df with index and then the corresponding lat and longs
pd.DataFrame({"location_index" : location_ids, 
              "lat" : kept_latitudes,
              "lon" : kept_longitudes
}).to_csv(working_dir / "index_map.csv", index = False)

#############
# WORK ON CLIMATE
#############

first_year = None
num_years = None

for file_suffix, variable_info in climate_config["variables"].items():
    var = variable_info["name"]
    kind = variable_info["kind"]

    climate = xr.open_dataset(
        build_climate_file_path(var), use_cftime = True)[var]
    lat_name, lon_name = get_coord_names(climate.to_dataset())

    cells = climate.sel({lat_name: cell_latitude, lon_name: cell_longitude}, method = "nearest")
    cells = convert_to_gregorian(cells).load()
    cells = cells.transpose("time", "cell")

    years = np.unique(cells["time"].dt.year.values)
    n_years = len(years)

    assert cells.sizes["time"] == n_years * 365, f"{file_suffix}: {n_years * 365} days were expected, but we got {cells.sizes['time']}"
    assert np.isfinite(cells.values).all(), f"{file_suffix}: days remain that are NaN"

    if first_year is None:
        first_year = int(years[0])

    daily_vals = cells.values
    yearly_by_cell = daily_vals.reshape(n_years, 365, n_cells)
    yearly_by_cell = np.pad(yearly_by_cell, ((0, 0), (0, 1), (0, 0)),
                        mode="constant", constant_values=0)

    if kind == "temperature":
        yearly_by_cell = yearly_by_cell + 273.15

    for cell_num, loc_id in enumerate(location_ids):
        single_cell = yearly_by_cell[:, :, cell_num].astype(np.float32)
        np.save(climate_output_dir / f"{loc_id}_{file_suffix}.npy", single_cell)
last_usable_year = first_year + n_years - 2
(working_dir / "climate_start_year.txt").write_text(str(first_year))
print(f"Climate start year = {first_year}, end_year is {last_usable_year}")

#####################
# CROP CALENDAR
#####################
pd.DataFrame({
    "location_index" : location_ids,
    "planting_date" : planting_day_of_year[kept_rows].astype(int),
    "harvest_date" : harvest_day_of_year[kept_rows].astype(int)
}).to_csv(pipeline_input_dir / "crop_calendar.csv", index = False)


#########################
# SOIL DATASET
#########################
soil_dir = Path(config["soil"]["dir"])
soil_files = config["soil"]["files"]

soil_percent = {}
soil_depths = None

for texture, file in soil_files.items():
    soil_dataset = xr.open_dataset(soil_dir / file)
    soil_lat_name, soil_lon_name = get_coord_names(soil_dataset)
    vals = soil_dataset[texture.upper()].sel({soil_lat_name: cell_latitude, soil_lon_name: cell_longitude}, method = "nearest").values
    if np.nanmax(vals) <= 1.1:
        vals = vals * 100
    soil_percent[texture] = vals
    soil_depths = soil_dataset["depth"].values

soil_rows = []
for depth_num, depth_cm in enumerate(soil_depths):
    for cell_num, location_id in enumerate(location_ids):
        sand = soil_percent["sand"][depth_num, cell_num]
        silt = soil_percent["silt"][depth_num, cell_num]
        clay = soil_percent["clay"][depth_num, cell_num]
        if np.isfinite(sand) and np.isfinite(silt) and np.isfinite(clay):
            soil_rows.append([location_id, int(round(float(depth_cm))), float(sand), float(silt), float(clay)])

soil_table = pd.DataFrame(soil_rows, columns = ["location_index", "depth", "sand", "silt", "clay"])
soil_table = soil_table.sort_values(["location_index", "depth"])
soil_table.to_csv(pipeline_input_dir / "soil_inputs.csv", index = False)
