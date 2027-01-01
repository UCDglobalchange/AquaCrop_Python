import xarray as xr
import numpy as np
import pandas as pd
from pathlib import Path
import yaml 
import argparse 

###########################
# PARSER 
###########################
parser = argparse.ArgumentParser()
parser.add_argument("--config", default = str(Path(__file__).parent.parent / "config.yaml"))
parser.add_argument("--parameters", default = "wu2025")
arguments = parser.parse_args()

with open(arguments.config) as config_file:
    config = yaml.safe_load(config_file)

reference_directory = Path(config["repo_root"]) / "Manuscript/GGCMI_evaluation_input"
combined_directory = Path(config["working_root"]) / "combined"
years = np.arange(1980, 2010)

#########################
# FUNCS
#########################
def get_national_yield(yields, area):
    return yields.weighted(area).mean(["latitude", "longitude"]).values

def get_anomalies(national_yield):
    moving_average = pd.Series(national_yield).rolling(5, center = True, min_periods = 1).mean()
    return national_yield - moving_average.values

def get_correlation(first, second):
    return np.corrcoef(first, second)[0, 1]


##############################
# LOAD DATA
##############################
area = xr.open_dataset(Path(config["repo_root"]) / config["maize_area"]).fillna(0)
area = area.rename({"lat" : "latitude", "lon" : "longitude"})
rainfed_area = area["rainfed_growing_area"]
irrigated_area = area["irrigated_growing_area"]
total_area = area["total_growing_area"]

shuaiqi_published = {}
for management in ["rainfed", "irrigated"]:
    yields = xr.open_dataset(reference_directory / f"AquaCrop_{management}_Yield_HWSD_Harmnon.nc")["crop_yield"]
    yields = yields.rename({"time": "year", "lat": "latitude", "lon": "longitude"})
    shuaiqi_published[management] = yields.sel(year = years)
shuaiqi_published["combined"] = (shuaiqi_published["rainfed"] * rainfed_area + shuaiqi_published["irrigated"] * irrigated_area) / (rainfed_area + irrigated_area)

fao = pd.read_csv(reference_directory / "FAO_STAT.csv")
fao = fao[(fao["Element"] == "Yield") & (fao["Year"].isin(years))].sort_values("Year")
fao_yield = fao["Value"].values / 1000
published_national = get_national_yield(shuaiqi_published["combined"], total_area)
print(f" Official US yields (FAO) : {fao_yield.mean():.2f} tons/ha")
print(f" Shuaiqi's published yields : {published_national.mean():.2f} tons/ha")
print(f" Shuaiqi's year-to-year correlation with FAO : {get_correlation(get_anomalies(published_national), get_anomalies(fao_yield)):.2f}")

########################################
# COMPARE WITH OUR OUTPUTS
########################################
for calendar in ["sage", "ggcmi"]:
    data = xr.open_dataset(combined_directory / f"agmerra_observed_{arguments.parameters}_{calendar}.nc").sel(year = years)
    ours = {
        "rainfed" : data["yield"].sel(management = "rainfed"),
        "irrigated" : data["yield"].sel(management = "irrigated"),
        "combined" : data["yield_combined"]
    }
    print(f"\n{calendar.upper()} calendar")
    for name in ours:
        in_both = ours[name].notnull().all("year") & shuaiqi_published[name].notnull().all("year") & (total_area > 0)
        our_yield = ours[name].where(in_both)
        published_yield = shuaiqi_published[name].where(in_both)

        our_national = get_national_yield(our_yield, total_area)
        reference_national = get_national_yield(published_yield, total_area)
        across_cells = xr.corr(our_yield.mean("year"), published_yield.mean("year")).item()
        across_years = get_correlation(our_national, reference_national)
        print(f"{name}, {int(in_both.sum())} cells, YIELDS: ours -> {our_national.mean():.2f}, Shuaiqi -> {reference_national.mean():.2f}")
        print(f" Correlation across cells {across_cells:.2f}, across years {across_years:.2f}")

    our_national = get_national_yield(ours["combined"], total_area)
    print(f" Year to year correlation with FAO -> {get_correlation(get_anomalies(our_national), get_anomalies(fao_yield)):.2f}")

