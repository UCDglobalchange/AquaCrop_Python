import xarray as xr
import numpy as np
import argparse
from pathlib import Path
import yaml

#######################
# PARSER
#######################
parser = argparse.ArgumentParser()
parser.add_argument("--config", default = str(Path(__file__).parent.parent / "config.yaml"))
parser.add_argument("--run", required = True, help = "Corresponding file name in combined -> e.g., agmerra_observed_wu2025_sage")
arguments = parser.parse_args()

with open(arguments.config) as config_file:
    config = yaml.safe_load(config_file)

data = xr.open_dataset(Path(config["working_root"]) / "combined" / f"{arguments.run}.nc")
maize_area = data["maize_area"].fillna(0)
data = data.where(maize_area > 0)

##########
# FUNCS 
##########
def get_average(values):
    return values.weighted(maize_area).mean().item()

def get_percent(condition, values):
    return 100 * get_average(condition.where(values.notnull()))

######################
# CHECK OUTPUTS
######################
for management in ["rainfed", "irrigated"]:
    run = data.sel(management = management)
    yields = run["yield"]
    difference = abs(run["biomass"] * run["harvest_index"] - yields).max().item()

    print(f"{management.upper()}")
    print(f" Yield: average {get_average(yields):.2f} tons/ha, highest = {yields.max().item():.2f}")
    print(f" Yield of zero: {get_percent(yields == 0, yields):.1f}% of seasons")
    print(f" Biomass x Harvest Index : Largest difference from yields {difference:.4f} tons/ha")
    print(f" Season Lenght : average -> {get_average(run['season_days']):.0f} days, from {run['season_days'].min().item():.0f} to {run['season_days'].max().item():.0f}")
    print(f" Seasons cut short: {get_percent(run['canopy_at_harvest'] > 0.05, yields):.1f}%")
    print(f" Irrigation: average {get_average(run['irrigation']):.0f} mm, highest {run['irrigation'].max().item():.0f}")
    print(f" Transpiration: average {get_average(run['transpiration']):.0f} mm")
    print(f" Soil evaporation: average {get_average(run['soil_evaporation']):.0f} mm")
    print(f" Transpiration ratio: average {get_average(run['transpiration_ratio']):.2f}")

################################
# COMPARE RAINFED AND IRRIGATED
################################
rainfed_yield = data["yield"].sel(management = "rainfed")
irrigated_yield = data["yield"].sel(management = "irrigated")
print(f"Rainfed vs Irrigated")
print(f" Rainfed higher by over 0.5 ton/ha: {get_percent(rainfed_yield > irrigated_yield + 0.5, rainfed_yield):.1f}% of seasons")

national_rainfed = rainfed_yield.weighted(maize_area).mean(["latitude", "longitude"]).to_series()
print(f"Lowest Rainfed Years : {national_rainfed.sort_values().head(5).round(2).to_string(header = False)}")

