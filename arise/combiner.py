import argparse
import yaml
import pandas as pd
import xarray as xr
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--config", default = str(Path(__file__).parent / "config.yaml"))
parser.add_argument("--scenario", required = True)
parser.add_argument("--parameters", default = "wu2025")
parser.add_argument("--calendar", default = "ggcmi")
arguments = parser.parse_args()

config = yaml.safe_load(open(arguments.config))
run_name = f"{arguments.parameters}_{arguments.calendar}"
scenario_dir = Path(config["working_root"]) / arguments.scenario
output_dir = Path(config["working_root"]) / "combined"
output_dir.mkdir(exist_ok = True)

first_year, last_year = config["scenarios"][arguments.scenario]["years"]
n_years = last_year - first_year + 1

area = xr.open_dataset(Path(config["repo_root"]) / config["maize_area"]).rename({"lat": "latitude", "lon": "longitude"})
units = {
    "yield": "t/ha",
    "biomass": "t/ha",
    "harvest_index": f"fraction",
    "season_days": "days from planting to maturity or harvest",
    "max_canopy": f"fraction of ground covered",
    "canopy_at_harvest": f"fraction",
    "pollination": f"fraction of flowers pollinated",
    "transpiration_ratio": "actual / potential",
    "transpiration": "mm/season",
    "soil_evaporation": "mm/season",
    "irrigation": "mm/season"
}

for member_dir in sorted(folder for folder in scenario_dir.iterdir() if folder.is_dir()):
    n_cells = len(pd.read_csv(member_dir / "input" / "crop_calendar.csv"))
    managements = []

    for management in ("rainfed", "irrigated"):
        files = sorted((member_dir / f"yields_{run_name}").glob(f"{management}_*.csv"))
        table = pd.concat([pd.read_csv(file) for file in files]) if files else pd.DataFrame()
        if len(table) != n_cells * n_years:
            print(f"{member_dir.name} {management}: {len(table)} of {n_cells * n_years} rows, NOT COMBINED")
            continue
        managements.append(table.set_index(["year", "latitude", "longitude"]).to_xarray().expand_dims(management = [management]))

    if len(managements) < 2:
        continue

    data = xr.concat(managements, dim = "management").reindex_like(area[["latitude", "longitude"]], method = "nearest", tolerance = 0.01)
    for name, unit in units.items():
        data[name].attrs["units"] = unit

    # Rainfed and irrigated yields combined by maize area 
    rainfed_area = area["rainfed_growing_area"].fillna(0)
    irrigated_area = area["irrigated_growing_area"].fillna(0)
    data["yield_combined"] = ((data["yield"].sel(management = "rainfed", drop = True) * rainfed_area
                               + data["yield"].sel(management = "irrigated", drop = True) * irrigated_area)
                              / (rainfed_area + irrigated_area))
    data["yield_combined"].attrs["units"] = "t/ha"
    data["maize_area"] = area["total_growing_area"]

    data.to_netcdf(output_dir / f"{arguments.scenario}_{member_dir.name}_{run_name}.nc")

    national = data["yield_combined"].weighted(data["maize_area"].fillna(0)).mean(["latitude", "longitude"])
    canopy = data["canopy_at_harvest"].sel(management = "rainfed")
    cut_short = (canopy > 0.05).where(canopy.notnull()).weighted(data["maize_area"].fillna(0)).mean()
    print(f"{member_dir.name}: {n_cells} cells, area-weighted yield {national.mean().item():.2f} t/ha, "
          f"rainfed seasons cut short {100 * cut_short.item():.0f}%")
