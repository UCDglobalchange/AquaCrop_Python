import argparse
import yaml
import numpy as np 
import pandas as pd 
import xarray as xr
from pathlib import Path 

parser = argparse.ArgumentParser()
parser.add_argument("--config", required = True)
parser.add_argument("--model", required = True)
parser.add_argument("--scenario", required = True)
parser.add_argument("--management", required = True, choices = ["rainfed", "irrigated"])
arguments = parser.parse_args()

config = yaml.safe_load(open(arguments.config))
model = arguments.model
scenario = arguments.scenario
management = arguments.management

working_directory = Path(config["working_root"]) / f"{model}_{scenario}"
yield_directory = working_directory / "yields"

chunk_files = sorted(yield_directory.glob(f"yield_{management}_*.csv"))
if not chunk_files:
    raise SystemExit(f"No chunk files in {yield_directory} for {management}")

yields = pd.concat([pd.read_csv(chunk_file, dtype = {"location_index" : str}) for chunk_file in chunk_files], 
                   ignore_index = True)

index_map = pd.read_csv(working_directory / "index_map.csv", dtype = {"location_index" : str})
yields = yields.merge(index_map, on = "location_index", how = "left")

climate_config = config["climate"]
first_var_name = next(iter(climate_config["variables"].values()))["name"]
reference_path = Path(climate_config["base_dir"]) / climate_config["file_pattern"].format(var = first_var_name, model = model, scenario = scenario)
reference_grid = xr.open_dataset(reference_path)
lat_name, lon_name = (("latitude", "longitude") if "latitude" in reference_grid.coords else ("lat", "lon"))
grid_lats = reference_grid[lat_name].values
grid_lons = reference_grid[lon_name].values


simulation_years = np.sort(yields["year"].unique())
year_to_index = {int(year) : position for position, year in enumerate(simulation_years)}

yield_grid = np.full((len(simulation_years), 
                      len(grid_lats), 
                      len(grid_lons)), 
                      np.nan, 
                      dtype = np.float32)

latitude_indices = np.abs(grid_lats[:, None] - yields["lat"].values[None, :]).argmin(axis = 0)
longitude_indices = np.abs(grid_lons[:, None] - yields["lon"].values[None, :]).argmin(axis = 0)
year_indices = yields["year"].map(year_to_index).values

yield_grid[year_indices, latitude_indices, longitude_indices] = yields["yield"].values.astype(np.float32)

output_dataset = xr.Dataset(
    {"corn_yield" : (["year", lat_name, lon_name], yield_grid)},
    coords = {"year" : simulation_years,
              lat_name : grid_lats,
              lon_name : grid_lons}
)

output_dataset["corn_yield"].attrs["units"] = "ton/ha"
output_dataset.attrs.update(model = model, scenario = scenario, management = management, source = "AquaCrop Pipeline")

output_file = yield_directory / f"corn_yield_{model}_{scenario}_{management}_CONUS.nc"
output_dataset.to_netcdf(output_file)