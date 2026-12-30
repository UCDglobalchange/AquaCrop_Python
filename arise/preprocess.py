import numpy as np
import pandas as pd
import xarray as xr
import geopandas as gpd
import argparse
import yaml
import regionmask
from pathlib import Path
from scipy.spatial import cKDTree

############
# PARSER
############
parser = argparse.ArgumentParser()
parser.add_argument("--config", default = str(Path(__file__).parent / "config.yaml"))
parser.add_argument("--scenario", required = True)
parser.add_argument("--member", required = True, help = "Folder name, for ex) member1 or ensemble1")
arguments = parser.parse_args()

with open(arguments.config) as config_file:
    config = yaml.safe_load(config_file)
scenario = arguments.scenario
member = arguments.member

source = config["scenarios"][scenario]["source"]
first_year, last_year = config["scenarios"][scenario]["years"]
n_years = last_year - first_year + 1
spinup_years = config["spinup_years"]

climate_config = config["climate"][source]
inputs_dir = Path(config["inputs_dir"])

#All members get their own folders
output_dir = Path(config["working_root"]) / scenario / member / "input"
climate_output_dir = output_dir / "climate"
climate_output_dir.mkdir(parents = True, exist_ok = True)

#############
# HELPERS
#############
def get_coord_names(ds):
    return ("latitude", "longitude") if "latitude" in ds.coords else ("lat", "lon")

def build_climate_file_path(var):
    file_name = var
    if "files" in climate_config and var in climate_config["files"]:
        file_name = climate_config["files"][var]
    return climate_config["pattern"].format(scenario = scenario, member = member, var = file_name)

def get_nearest_values(latitudes, longitudes, values):
    #For our cells, if there isn't a value then take the value of the closest point that is not NAN
    latitudes, longitudes, values = np.ravel(latitudes), np.ravel(longitudes), np.ravel(values)
    has_data = np.isfinite(values)
    points_w_data = np.column_stack([latitudes[has_data], longitudes[has_data]])
    our_cells = np.column_stack([kept_latitudes, kept_longitudes])
    distance, nearest_point = cKDTree(points_w_data).query(our_cells)
    return values[has_data][nearest_point], distance

#####################
# CELL LIST OF VALID
#####################
#Start with grid cells within CONUS and use the same shapefile that we used to regrid
maize_ds = xr.open_dataset(Path(config["repo_root"]) / config["maize_area"])
maize_area = maize_ds["total_growing_area"].fillna(0).values
states = gpd.read_file(config["states_file"])
conus = states[~states["STUSPS"].isin(["AK", "HI", "PR", "GU", "VI", "AS", "MP"])]
in_conus = regionmask.mask_geopandas(conus, maize_ds["lon"], maize_ds["lat"]).notnull().values 
grid_longitudes, grid_latitudes = np.meshgrid(maize_ds["lon"], maize_ds["lat"])
all_latitudes = grid_latitudes[in_conus]
all_longitudes = grid_longitudes[in_conus]
all_maize_area = maize_area[in_conus]
print(f"There are {len(all_latitudes)} CONUS cells & {(all_maize_area > 0).sum()} with maize")

##########################
# READ CLIMATE DATA
##########################
cell_latitude = xr.DataArray(all_latitudes, dims = "cell")
cell_longitude = xr.DataArray(all_longitudes, dims = "cell")
daily_climate = {}
cells_retain = np.ones(len(all_latitudes), dtype = bool)

for file_suffix, var in climate_config["names"].items():
    climate = xr.open_dataset(build_climate_file_path(var))[var]
    lat_name, lon_name = get_coord_names(climate)
    climate = climate.convert_calendar("noleap")
    climate = climate.sel(time = slice(str(first_year), str(last_year)))
    #Stop script if a file does not cover all of CONUS 
    cells = climate.sel({lat_name : cell_latitude, lon_name : cell_longitude}, method = "nearest", tolerance = 0.25)
    daily_vals = cells.transpose("time", "cell").values

    assert len(daily_vals) == n_years * 365, f"{file_suffix} : {n_years * 365} days were expected here, but the files has {len(daily_vals)}"

    if file_suffix in ("tmmn", "tmmx") and np.nanmean(daily_vals) < 100:
        daily_vals = daily_vals + 273.15

    has_all_days = np.isfinite(daily_vals).all(axis = 0)
    cells_retain = cells_retain & has_all_days
    print(f"{file_suffix} : {(~has_all_days).sum()} cells that have missing values ")

    daily_climate[file_suffix] = daily_vals

#only keep cells where all four variables are available
kept_rows = np.where(cells_retain)[0]
kept_latitudes = all_latitudes[kept_rows]
kept_longitudes = all_longitudes[kept_rows]
location_ids = [str(row) for row in kept_rows]
n_cells = len(kept_rows)
print(f"{n_cells} cells kept")

#############
# SAVE CLIMATE
#############
for file_suffix, daily_vals in daily_climate.items():
    yearly_by_cell = daily_vals[:, kept_rows].reshape(n_years, 365, n_cells)

    #Repeat first years for spinup, and last year because AquaCrop reads one year ahead
    spinup = yearly_by_cell[:spinup_years]
    extra_year = yearly_by_cell[-1:]
    yearly_by_cell = np.concatenate([spinup, yearly_by_cell, extra_year])

    #AquaCrop wants 366 days, so extra day is filled w 0
    yearly_by_cell = np.pad(yearly_by_cell, ((0, 0), (0, 1), (0, 0)), mode = "constant", constant_values = 0)
    print(f"{file_suffix}: mean {yearly_by_cell[:, :365].mean():.2f}, shape {yearly_by_cell.shape}")
    for cell_num, loc_id in enumerate(location_ids):
        single_cell = yearly_by_cell[:, :, cell_num].astype(np.float32)
        np.save(climate_output_dir / f"{loc_id}_{file_suffix}.npy", single_cell)

##########################
# CROP CALENDAR
##########################
crop_calendar = pd.DataFrame({
    "location_index" : location_ids,
    "latitude" : kept_latitudes,
    "longitude" : kept_longitudes,
    "maize_area" : all_maize_area[kept_rows]
})

#GGCMI has separate dates for rainfed and irrigated maize
ggcmi_config = config["calendars"]["ggcmi"]

for management in ("rainfed", "irrigated"):
    ggcmi = xr.open_dataset(inputs_dir / ggcmi_config[management], decode_times = False)
    ggcmi_longitudes, ggcmi_latitudes = np.meshgrid(ggcmi["lon"], ggcmi["lat"])
    planting_date, ggcmi_distance = get_nearest_values(ggcmi_latitudes, ggcmi_longitudes, ggcmi["planting_day"].values)
    season_length, _ = get_nearest_values(ggcmi_latitudes, ggcmi_longitudes, ggcmi["growing_season_length"].values)
    harvest_date = planting_date + season_length
    harvest_date = np.minimum(harvest_date, 365)

    crop_calendar[f"planting_ggcmi_{management}"] = planting_date.round().astype(int)
    crop_calendar[f"harvest_ggcmi_{management}"] = harvest_date.round().astype(int)

#Sage has one date for both types, and the cols are in lat, lon, doy
sage_planting = np.load(inputs_dir / config["calendars"]["sage"]["planting"])
sage_harvest = np.load(inputs_dir / config["calendars"]["sage"]["harvest"])

planting_date, sage_distance = get_nearest_values(sage_planting[:, 0], sage_planting[:, 1], sage_planting[:, 2])
harvest_date, _ = get_nearest_values(sage_harvest[:, 0], sage_harvest[:, 1], sage_harvest[:, 2])
for management in ("rainfed", "irrigated"):
    crop_calendar[f"planting_sage_{management}"] = planting_date.round().astype(int)
    crop_calendar[f"harvest_sage_{management}"] = harvest_date.round().astype(int)

#Col showing how far away a date came from for a cell in degrees, 0 means it has its own date
crop_calendar["ggcmi_distance"] = ggcmi_distance.round(2)
crop_calendar["sage_distance"] = sage_distance.round(2)
print(f"Cells that use a neighbors's date: GGCMI {(ggcmi_distance > 0.25).sum()}, SAGE = {(sage_distance > 0.25).sum()}")
crop_calendar.to_csv(output_dir / "crop_calendar.csv", index = False)

####################
# SOIL DATASET
####################
soil_files = config["soil"]["files"]
soil_depths = config["soil"]["depths"]
soil_percent = {}
for texture, file in soil_files.items():
    soil_dataset = xr.open_dataset(inputs_dir / file)
    soil_percent[texture] = soil_dataset[texture.upper()].transpose("depth", "lat", "lon").values
soil_longitudes, soil_latitudes = np.meshgrid(soil_dataset["lon"], soil_dataset["lat"])

#Sand, silt, clay should add to 100% -> water and rock should count as missing
total_percent = soil_percent["sand"] + soil_percent["silt"] + soil_percent["clay"]
has_soil = total_percent > 50

soil_rows = []
for depth_num, depth_cm in enumerate(soil_depths):
    nearest_soil = {}

    for texture in soil_files:
        top_layer = np.where(has_soil[0], soil_percent[texture][0], np.nan)
        this_layer = np.where(has_soil[depth_num], soil_percent[texture][depth_num], np.nan)

        #Shallow soils have oonly one layer, so use top again
        this_layer = np.where(np.isnan(this_layer), top_layer, this_layer)
        nearest_soil[texture], _ = get_nearest_values(soil_latitudes, soil_longitudes, this_layer)

    for cell_num, loc_id in enumerate(location_ids):
        sand = nearest_soil["sand"][cell_num]
        silt = nearest_soil["silt"][cell_num]
        clay = nearest_soil["clay"][cell_num]
        soil_rows.append([loc_id, depth_cm, sand, silt, clay])

soil_table = pd.DataFrame(soil_rows, columns = ["location_index", "depth", "sand", "silt", "clay"])
soil_table = soil_table.sort_values(["location_index", "depth"])
soil_table.to_csv(output_dir / "soil_inputs.csv", index = False)
print("ALL DONE")