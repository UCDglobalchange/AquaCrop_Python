
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.cm as cm
import matplotlib.colors as colors
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# =============================================================================
# User settings: edit paths and parameters here
# =============================================================================

CORN_ROOT = Path("/group/moniergrp/shqwu/CORN_county")
SIMULATION_DATA_DIR = CORN_ROOT / "Aquacrop_simulation_data"
CLIMATE_DIR = Path("/group/moniergrp/shqwu/county_gridmet")

USDA_YIELD_CSV_FORMAT = "Corn_{state}_county.csv"
USDA_PRODUCTION_CSV_FORMAT = "Corn_Production_{state}_county.csv"

ALL_COUNTY_SSURGO_CSV = SIMULATION_DATA_DIR / "All_county_ssurgo_simulation_period.csv"
IRRIGATED_COUNTY_SSURGO_CSV = SIMULATION_DATA_DIR / "Irrigated_county_ssurgo_simulation_period.csv"
RAINFED_COUNTY_SSURGO_CSV = SIMULATION_DATA_DIR / "Rainfed_county_ssurgo_simulation_period.csv"

STATE_PLANTING_DOY_NPY = SIMULATION_DATA_DIR / "state_PL_sage_str.npy"
STATE_HARVEST_DOY_NPY = SIMULATION_DATA_DIR / "state_HD_sage_str.npy"

CLIMATE_START_YEAR = 1979
CLIMATE_FILE_FORMAT = "{fips}_{variable}.npy"  # variables: pr, tmmn, tmmx

COUNTY_SHAPEFILE = Path("/group/moniergrp/shqwu/County_Shapefile_2025/tl_2025_us_county.shp")
GREAT_LAKES_SHAPEFILE = SIMULATION_DATA_DIR / "GreatLakes_shapefile" / "GL250325_lam.shp"
MIRCA_IRRIGATED_PERCENTAGE_NC = (
    CORN_ROOT / "MIRCA2000" / "monthly_growing_area_grids" / "crop_02_irrigated_percentage.nc"
)

PLOT_INPUT_DIR = SIMULATION_DATA_DIR / "manuscript_plot_inputs"
FIGURE_OUTPUT_DIR = SIMULATION_DATA_DIR / "manuscript_figure_outputs_subplot_colorbars"

START_BOUND = 1985
END_BOUND = 2015
CONSECUTIVE_YEAR_WINDOW = 20
WINDOW_TARGET_YEAR = 2000
IRRIGATION_THRESHOLD = 90.0
USE_CACHED_COUNTY_IRRIGATION = True

DPI_PNG = 600
DPI_PDF = 300
REGION_TITLE_FONTSIZE = 16
SUPTITLE_FONTSIZE = 18
COLORBAR_TICK_FONTSIZE = 9
COLORBAR_LABEL_FONTSIZE = 9
COLORBAR_LABEL = "Production (BU)"
COLORBAR_WIDTH_FRACTION = 0.72
COLORBAR_HEIGHT = 0.010
COLORBAR_Y_OFFSET = 0.032
SINGLE_COUNTY_COLOR = "blue"

COMBINED_MAP_OUTPUT_PATH = FIGURE_OUTPUT_DIR / "Combined_map_distribution_updated_color.png"


# =============================================================================
# Constants
# =============================================================================

STATE_LIST = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
]

EXCLUDE_STATE_FIPS = ["02", "15", "60", "66", "69", "72", "78"]
REGIONS = ["LL", "LM", "LH", "ML", "MM", "MH", "HL", "HM", "HH"]
MERCATOR = "EPSG:3857"

YIELD_ALL = "CORN, GRAIN - YIELD, MEASURED IN BU / ACRE"
YIELD_IRRIGATED = "CORN, GRAIN, IRRIGATED - YIELD, MEASURED IN BU / ACRE"
YIELD_RAINFED = "CORN, GRAIN, NON-IRRIGATED - YIELD, MEASURED IN BU / ACRE"

PRODUCTION_ALL = "CORN, GRAIN - PRODUCTION, MEASURED IN BU"
PRODUCTION_IRRIGATED = "CORN, GRAIN, IRRIGATED - PRODUCTION, MEASURED IN BU"
PRODUCTION_RAINFED = "CORN, GRAIN, NON-IRRIGATED - PRODUCTION, MEASURED IN BU"

RAINFED_CALIBRATED_FIPS = [
    "27127", "55027", "36065", "31159", "17011", "29147", "48491", "47183", "37013"
]
IRRIGATED_CALIBRATED_FIPS = [
    "08087", "38017", "30017", "46023", "31141", "06077", "05021", "20155"
]

COLOR_ALL_SSURGO = (255 / 255, 195 / 255, 255 / 255)
COLOR_MIRCA_IRRIGATED = (200 / 255, 249 / 255, 200 / 255)
COLOR_MIRCA_RAINFED = (255 / 255, 238 / 255, 178 / 255)
COLOR_USDA_IRRIGATED = (60 / 255, 160 / 255, 60 / 255)
COLOR_USDA_RAINFED = (200 / 255, 150 / 255, 80 / 255)
COLOR_USDA_BOTH = (165 / 255, 106 / 255, 193 / 255)


# =============================================================================
# Reused calculation utilities
# =============================================================================

def normalize_fips(series: pd.Series, width: int = 5) -> pd.Series:
    return series.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(width)


def is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def has_consecutive_window(
    years,
    window: int = CONSECUTIVE_YEAR_WINDOW,
    start_bound: int = START_BOUND,
    end_bound: int = END_BOUND,
) -> bool:
    years_set = set(int(y) for y in years)
    for start_year in range(start_bound, end_bound - window + 2):
        if set(range(start_year, start_year + window)).issubset(years_set):
            return True
    return False


def best_consecutive_window(
    years,
    window: int = CONSECUTIVE_YEAR_WINDOW,
    start_bound: int = START_BOUND,
    end_bound: int = END_BOUND,
    target: int = WINDOW_TARGET_YEAR,
) -> tuple[int | None, int | None]:
    years_set = set(int(y) for y in years)
    best_start = None
    best_diff = None
    for start_year in range(start_bound, end_bound - window + 2):
        block = set(range(start_year, start_year + window))
        if not block.issubset(years_set):
            continue
        center = (start_year + (start_year + window - 1)) / 2.0
        diff = abs(center - target)
        if best_diff is None or diff < best_diff or (diff == best_diff and start_year > best_start):
            best_diff = diff
            best_start = start_year
    if best_start is None:
        return None, None
    return best_start, best_start + window - 1


def classify_regions_percentile(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    temp_p20 = df["avg_daily_mean_temperature"].quantile(0.2)
    temp_p40 = df["avg_daily_mean_temperature"].quantile(0.4)
    temp_p60 = df["avg_daily_mean_temperature"].quantile(0.6)
    temp_p80 = df["avg_daily_mean_temperature"].quantile(0.8)
    precip_p20 = df["avg_precipitation"].quantile(0.2)
    precip_p40 = df["avg_precipitation"].quantile(0.4)
    precip_p60 = df["avg_precipitation"].quantile(0.6)
    precip_p80 = df["avg_precipitation"].quantile(0.8)

    df["temp_region"] = pd.cut(
        df["avg_daily_mean_temperature"],
        bins=[-np.inf, temp_p20, temp_p40, temp_p60, temp_p80, np.inf],
        labels=["L", "LNAN", "M", "HAN", "H"],
    )
    df["precip_region"] = pd.cut(
        df["avg_precipitation"],
        bins=[-np.inf, precip_p20, precip_p40, precip_p60, precip_p80, np.inf],
        labels=["L", "LNAN", "M", "HAN", "H"],
    )
    df["region"] = df["temp_region"].astype(str) + df["precip_region"].astype(str)
    return df


def combine_usda_first(usda: pd.DataFrame, mirca: pd.DataFrame) -> pd.DataFrame:
    usda = usda.copy()
    mirca = mirca.copy()
    usda["FIPS_code"] = normalize_fips(usda["FIPS_code"])
    mirca["FIPS_code"] = normalize_fips(mirca["FIPS_code"])
    combined = usda.set_index("FIPS_code").combine_first(mirca.set_index("FIPS_code"))
    return combined.reset_index()


def summarize_growing_season_climate(
    county_windows: pd.DataFrame,
    planting_by_state: dict[str, int],
    harvest_by_state: dict[str, int],
) -> pd.DataFrame:
    county_windows = county_windows.copy()
    county_windows["county_fips_code"] = normalize_fips(county_windows["county_fips_code"])
    windows_lookup = (
        county_windows[["county_fips_code", "window_start", "window_end"]]
        .drop_duplicates()
        .set_index("county_fips_code")
        .to_dict("index")
    )

    results = {}
    for fips in county_windows["county_fips_code"].drop_duplicates():
        state_fips = fips[:2]
        if state_fips not in planting_by_state or state_fips not in harvest_by_state:
            continue
        if fips not in windows_lookup:
            continue

        window_start = int(windows_lookup[fips]["window_start"])
        window_end = int(windows_lookup[fips]["window_end"])
        plant_day = planting_by_state[state_fips]
        harvest_day = harvest_by_state[state_fips]

        paths = {
            variable: CLIMATE_DIR / CLIMATE_FILE_FORMAT.format(fips=fips, variable=variable)
            for variable in ("pr", "tmmn", "tmmx")
        }
        if not all(path.exists() for path in paths.values()):
            continue

        pr_data = np.load(paths["pr"])
        tmmn_data = np.load(paths["tmmn"])
        tmmx_data = np.load(paths["tmmx"])

        yearly_precip = []
        yearly_mean_temperature = []
        for index in range(pr_data.shape[0]):
            current_year = CLIMATE_START_YEAR + index
            if current_year < window_start or current_year > window_end:
                continue

            if is_leap_year(current_year):
                pr_year = pr_data[index, :]
                tmmn_year = tmmn_data[index, :]
                tmmx_year = tmmx_data[index, :]
            else:
                pr_year = pr_data[index, 0:365]
                tmmn_year = tmmn_data[index, 0:365]
                tmmx_year = tmmx_data[index, 0:365]

            start_idx = plant_day - 1
            end_idx = min(harvest_day, pr_year.shape[0])
            pr_period = pr_year[start_idx:end_idx]
            tmmn_period = tmmn_year[start_idx:end_idx]
            tmmx_period = tmmx_year[start_idx:end_idx]
            yearly_precip.append(np.nansum(pr_period))
            yearly_mean_temperature.append(np.nanmean((tmmn_period + tmmx_period) / 2.0))

        if yearly_precip:
            results[fips] = {
                "avg_precipitation": float(np.mean(yearly_precip)),
                "avg_daily_mean_temperature": float(np.mean(yearly_mean_temperature) - 273.15),
                "window_start": window_start,
                "window_end": window_end,
            }

    out = pd.DataFrame.from_dict(results, orient="index")
    out.index.name = "FIPS_code"
    return out.reset_index()


def average_production(national_production: pd.DataFrame, windows: pd.DataFrame) -> pd.DataFrame:
    windows = windows.copy()
    windows["FIPS_code"] = normalize_fips(windows["FIPS_code"])
    merged = pd.merge(
        national_production,
        windows[["FIPS_code", "window_start", "window_end"]],
        left_on="county_fips_code",
        right_on="FIPS_code",
        how="inner",
    )
    merged = merged[
        (merged["year"] >= merged["window_start"]) & (merged["year"] <= merged["window_end"])
    ].copy()
    merged["Value"] = pd.to_numeric(
        merged["Value"].astype(str).str.replace(",", "", regex=False), errors="coerce"
    )
    grouped = merged.groupby(["FIPS_code", "short_desc"])["Value"].mean().reset_index()
    pivot = grouped.pivot(index="FIPS_code", columns="short_desc", values="Value").reset_index()
    for column in [PRODUCTION_ALL, PRODUCTION_IRRIGATED, PRODUCTION_RAINFED]:
        if column not in pivot.columns:
            pivot[column] = np.nan
    return pivot[["FIPS_code", PRODUCTION_ALL, PRODUCTION_IRRIGATED, PRODUCTION_RAINFED]]


def format_tick(value: float) -> str:
    if pd.isna(value):
        return ""
    abs_value = abs(value)
    if abs_value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if abs_value >= 1_000:
        return f"{value / 1_000:.0f}k"
    return f"{value:.0f}"


# =============================================================================
# Main step-by-step workflow
# =============================================================================

import geopandas as gpd
import shapely
import xarray as xr

PLOT_INPUT_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("Step 1: Read USDA yield and production CSV files.")
national_corn_tables = []
national_production_tables = []
for state in STATE_LIST:
    yield_path = CORN_ROOT / USDA_YIELD_CSV_FORMAT.format(state=state)
    production_path = CORN_ROOT / USDA_PRODUCTION_CSV_FORMAT.format(state=state)

    try:
        yield_df = pd.read_csv(yield_path, low_memory=False)
    except (pd.errors.EmptyDataError, FileNotFoundError):
        yield_df = None
    if yield_df is not None:
        yield_df["State"] = state
        national_corn_tables.append(yield_df)

    try:
        production_df = pd.read_csv(production_path, low_memory=False)
    except (pd.errors.EmptyDataError, FileNotFoundError):
        production_df = None
    if production_df is not None:
        production_df["State"] = state
        national_production_tables.append(production_df)

if not national_corn_tables:
    raise FileNotFoundError(f"No USDA yield CSV files found in {CORN_ROOT}")
if not national_production_tables:
    raise FileNotFoundError(f"No USDA production CSV files found in {CORN_ROOT}")

national_corn = pd.concat(national_corn_tables, ignore_index=True)
national_production = pd.concat(national_production_tables, ignore_index=True)

for df in [national_corn, national_production]:
    df.drop(df[df["county_name"] == "OTHER (COMBINED) COUNTIES"].index, inplace=True)
    df["county_fips_code"] = (
        df["state_fips_code"].astype(str).str.zfill(2)
        + df["county_code"].astype(str).str.zfill(3)
    )
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")

national_production = national_production.dropna(subset=["Value"]).copy()

print("Step 2: Read or calculate MIRCA county irrigated percentage.")
county_irrigation_path = PLOT_INPUT_DIR / "county_irrigated_percentage.csv"
if USE_CACHED_COUNTY_IRRIGATION and county_irrigation_path.exists():
    county_irrigation = pd.read_csv(county_irrigation_path, dtype={"county_FIPS": str})
else:
    ds = xr.open_dataset(MIRCA_IRRIGATED_PERCENTAGE_NC)
    da = ds["irrigated_percentage"]
    if da.lat[0] > da.lat[-1]:
        da_us = da.sel(lon=slice(-125, -66), lat=slice(50, 24))
    else:
        da_us = da.sel(lon=slice(-125, -66), lat=slice(24, 50))

    lon2d, lat2d = np.meshgrid(da_us.lon.values, da_us.lat.values)
    counties_for_irrigation = gpd.read_file(COUNTY_SHAPEFILE)
    counties_for_irrigation = counties_for_irrigation[
        ~counties_for_irrigation["STATEFP"].isin(EXCLUDE_STATE_FIPS)
    ].copy()
    if "NAMELSAD" in counties_for_irrigation.columns:
        counties_for_irrigation = counties_for_irrigation[
            counties_for_irrigation["NAMELSAD"].str.endswith(("County", "Parish"), na=False)
        ].copy()

    irrigation_rows = []
    for _, county in counties_for_irrigation.iterrows():
        polygon = county.geometry
        if hasattr(shapely, "contains_xy"):
            mask = shapely.contains_xy(polygon, lon2d, lat2d)
        else:
            from shapely import vectorized

            mask = vectorized.contains(polygon, lon2d, lat2d)
        values = da_us.values[mask]
        mean_value = np.nanmean(values) if values.size > 0 else np.nan
        irrigation_rows.append(
            {
                "county": county["NAME"],
                "state": county["STATEFP"],
                "irrigated_percentage": mean_value,
                "county_FIPS": str(county["GEOID"]).zfill(5),
            }
        )

    county_irrigation = pd.DataFrame(irrigation_rows)
    county_irrigation.to_csv(county_irrigation_path, index=False)

print("Step 3: Select counties with required USDA year windows and MIRCA irrigation classes.")
df_filtered = national_corn[
    (national_corn["prodn_practice_desc"] == "ALL PRODUCTION PRACTICES")
    & (national_corn["short_desc"] == YIELD_ALL)
].copy()
df_filtered = df_filtered[
    (df_filtered["year"] >= START_BOUND) & (df_filtered["year"] <= END_BOUND)
].copy()

counties_with_full_data = df_filtered.groupby("county_fips_code")["year"].apply(
    lambda years: has_consecutive_window(years)
)
valid_counties = counties_with_full_data[counties_with_full_data].index
df_final = df_filtered[df_filtered["county_fips_code"].isin(valid_counties)].copy()

county_irrigation = county_irrigation.copy()
county_irrigation["county_FIPS"] = normalize_fips(county_irrigation["county_FIPS"])
mirca_irrigated = county_irrigation[
    county_irrigation["irrigated_percentage"] >= IRRIGATION_THRESHOLD
].copy()
mirca_rainfed = county_irrigation[
    county_irrigation["irrigated_percentage"] <= (100 - IRRIGATION_THRESHOLD)
].copy()

county_irri_threshold_year_20 = pd.merge(
    mirca_irrigated,
    df_final,
    left_on="county_FIPS",
    right_on="county_fips_code",
    how="inner",
)
county_rainfed_threshold_year_20 = pd.merge(
    mirca_rainfed,
    df_final,
    left_on="county_FIPS",
    right_on="county_fips_code",
    how="inner",
)
county_full_data_all = pd.merge(
    county_irrigation,
    df_final,
    left_on="county_FIPS",
    right_on="county_fips_code",
    how="inner",
)

usda_irrigated = national_corn[national_corn["short_desc"] == YIELD_IRRIGATED].copy()
usda_irrigated = usda_irrigated[
    (usda_irrigated["year"] >= START_BOUND) & (usda_irrigated["year"] <= END_BOUND)
].copy()
valid_usda_irrigated = usda_irrigated.groupby("county_fips_code")["year"].apply(
    lambda years: has_consecutive_window(years)
)
county_usda_irrigated = usda_irrigated[
    usda_irrigated["county_fips_code"].isin(valid_usda_irrigated[valid_usda_irrigated].index)
].copy()

usda_rainfed = national_corn[national_corn["short_desc"] == YIELD_RAINFED].copy()
usda_rainfed = usda_rainfed[
    (usda_rainfed["year"] >= START_BOUND) & (usda_rainfed["year"] <= END_BOUND)
].copy()
valid_usda_rainfed = usda_rainfed.groupby("county_fips_code")["year"].apply(
    lambda years: has_consecutive_window(years)
)
county_usda_rainfed = usda_rainfed[
    usda_rainfed["county_fips_code"].isin(valid_usda_rainfed[valid_usda_rainfed].index)
].copy()

print("Step 4: Assign the best 20-year simulation window for each county.")
windows_mirca = df_final.groupby("county_fips_code")["year"].apply(
    lambda years: best_consecutive_window(years)
).apply(pd.Series)
windows_mirca.columns = ["window_start", "window_end"]
windows_mirca = windows_mirca.reset_index()

windows_usda_irrigated = county_usda_irrigated.groupby("county_fips_code")["year"].apply(
    lambda years: best_consecutive_window(years)
).apply(pd.Series)
windows_usda_irrigated.columns = ["window_start", "window_end"]
windows_usda_irrigated = windows_usda_irrigated.reset_index()

windows_usda_rainfed = county_usda_rainfed.groupby("county_fips_code")["year"].apply(
    lambda years: best_consecutive_window(years)
).apply(pd.Series)
windows_usda_rainfed.columns = ["window_start", "window_end"]
windows_usda_rainfed = windows_usda_rainfed.reset_index()

county_full_data_all = county_full_data_all.merge(windows_mirca, on="county_fips_code", how="left")
county_irri_threshold_year_20 = county_irri_threshold_year_20.merge(
    windows_mirca, on="county_fips_code", how="left"
)
county_rainfed_threshold_year_20 = county_rainfed_threshold_year_20.merge(
    windows_mirca, on="county_fips_code", how="left"
)
county_usda_irrigated = county_usda_irrigated.merge(
    windows_usda_irrigated, on="county_fips_code", how="left"
)
county_usda_rainfed = county_usda_rainfed.merge(
    windows_usda_rainfed, on="county_fips_code", how="left"
)

windows_mirca_for_production = windows_mirca.rename(columns={"county_fips_code": "FIPS_code"})
windows_usda_irrigated_for_production = windows_usda_irrigated.rename(
    columns={"county_fips_code": "FIPS_code"}
)
windows_usda_rainfed_for_production = windows_usda_rainfed.rename(
    columns={"county_fips_code": "FIPS_code"}
)

print("Step 5: Read state crop calendar and summarize growing-season climate.")
planting_data = np.load(STATE_PLANTING_DOY_NPY, allow_pickle=True)
harvest_data = np.load(STATE_HARVEST_DOY_NPY, allow_pickle=True)
planting_by_state = {str(row[0]).zfill(2): int(row[1]) for row in planting_data}
harvest_by_state = {str(row[0]).zfill(2): int(row[1]) for row in harvest_data}

results_df_usda_irrigated = summarize_growing_season_climate(
    county_usda_irrigated, planting_by_state, harvest_by_state
)
results_df_usda_rainfed = summarize_growing_season_climate(
    county_usda_rainfed, planting_by_state, harvest_by_state
)
results_df_mirca_irrigated = summarize_growing_season_climate(
    county_irri_threshold_year_20, planting_by_state, harvest_by_state
)
results_df_mirca_rainfed = summarize_growing_season_climate(
    county_rainfed_threshold_year_20, planting_by_state, harvest_by_state
)

print("Step 6: Combine USDA-first climate summaries and build county category table.")
combined_irrigated = combine_usda_first(results_df_usda_irrigated, results_df_mirca_irrigated)
combined_rainfed = combine_usda_first(results_df_usda_rainfed, results_df_mirca_rainfed)

all_ssurgo = pd.read_csv(ALL_COUNTY_SSURGO_CSV, dtype=str)
irrigated_ssurgo = pd.read_csv(IRRIGATED_COUNTY_SSURGO_CSV, dtype=str)
rainfed_ssurgo = pd.read_csv(RAINFED_COUNTY_SSURGO_CSV, dtype=str)
for df in [all_ssurgo, irrigated_ssurgo, rainfed_ssurgo]:
    df["FIPS_code"] = normalize_fips(df["FIPS_code"])

category_sets = {
    "in_all_ssurgo": set(normalize_fips(all_ssurgo["FIPS_code"])),
    "in_irrigated_ssurgo": set(normalize_fips(irrigated_ssurgo["FIPS_code"])),
    "in_rainfed_ssurgo": set(normalize_fips(rainfed_ssurgo["FIPS_code"])),
    "mirca_irrigated": set(normalize_fips(county_irri_threshold_year_20["county_fips_code"])),
    "mirca_rainfed": set(normalize_fips(county_rainfed_threshold_year_20["county_fips_code"])),
    "usda_irrigated": set(normalize_fips(county_usda_irrigated["county_fips_code"])),
    "usda_rainfed": set(normalize_fips(county_usda_rainfed["county_fips_code"])),
}
category_sets["usda_both"] = category_sets["usda_irrigated"] & category_sets["usda_rainfed"]
category_sets["ssurgo_missing"] = (
    category_sets["in_irrigated_ssurgo"].symmetric_difference(
        set(normalize_fips(combined_irrigated["FIPS_code"]))
    )
    | category_sets["in_rainfed_ssurgo"].symmetric_difference(
        set(normalize_fips(combined_rainfed["FIPS_code"]))
    )
)

category_rows = []
for fips in sorted(set().union(*category_sets.values())):
    row = {"FIPS_code": fips}
    for name, values in category_sets.items():
        row[name] = fips in values
    category_rows.append(row)
categories = pd.DataFrame(category_rows)

print("Step 7: Average USDA production and prepare plotting tables.")
usda_windows = pd.concat(
    [windows_usda_irrigated_for_production, windows_usda_rainfed_for_production],
    ignore_index=True,
).drop_duplicates("FIPS_code")
avg_production_usda = average_production(national_production, usda_windows)
avg_production_mirca_irrigated = average_production(national_production, results_df_mirca_irrigated)
avg_production_mirca_rainfed = average_production(national_production, results_df_mirca_rainfed)

prod_usda_irrigated = avg_production_usda[["FIPS_code", PRODUCTION_IRRIGATED]].rename(
    columns={PRODUCTION_IRRIGATED: "production_value"}
)
prod_mirca_irrigated = avg_production_mirca_irrigated[["FIPS_code", PRODUCTION_ALL]].rename(
    columns={PRODUCTION_ALL: "production_value"}
)
production_irrigated = combine_usda_first(prod_usda_irrigated, prod_mirca_irrigated)
irrigated_plot_data = classify_regions_percentile(combined_irrigated).merge(
    production_irrigated, on="FIPS_code", how="left"
)
irrigated_plot_data["is_calibrated"] = irrigated_plot_data["FIPS_code"].isin(
    set(normalize_fips(pd.Series(IRRIGATED_CALIBRATED_FIPS)))
)

prod_usda_rainfed = avg_production_usda[["FIPS_code", PRODUCTION_RAINFED]].rename(
    columns={PRODUCTION_RAINFED: "production_value"}
)
prod_mirca_rainfed = avg_production_mirca_rainfed[["FIPS_code", PRODUCTION_ALL]].rename(
    columns={PRODUCTION_ALL: "production_value"}
)
production_rainfed = combine_usda_first(prod_usda_rainfed, prod_mirca_rainfed)
rainfed_plot_data = classify_regions_percentile(combined_rainfed).merge(
    production_rainfed, on="FIPS_code", how="left"
)
rainfed_plot_data["is_calibrated"] = rainfed_plot_data["FIPS_code"].isin(
    set(normalize_fips(pd.Series(RAINFED_CALIBRATED_FIPS)))
)

output_paths = {
    "county_irrigated_percentage": county_irrigation_path,
    "county_selection_categories": PLOT_INPUT_DIR / "county_selection_categories.csv",
    "irrigated_region_plot_data": PLOT_INPUT_DIR / "irrigated_region_plot_data.csv",
    "rainfed_region_plot_data": PLOT_INPUT_DIR / "rainfed_region_plot_data.csv",
}
categories.to_csv(output_paths["county_selection_categories"], index=False)
irrigated_plot_data.to_csv(output_paths["irrigated_region_plot_data"], index=False)
rainfed_plot_data.to_csv(output_paths["rainfed_region_plot_data"], index=False)

print("Step 8: Load county and Great Lakes shapefiles, then derive state boundaries from counties.")
counties = gpd.read_file(COUNTY_SHAPEFILE).to_crs(MERCATOR)
lakes = gpd.read_file(GREAT_LAKES_SHAPEFILE).to_crs(counties.crs)
lakes_union = lakes.geometry.union_all() if hasattr(lakes.geometry, "union_all") else lakes.unary_union
counties["geometry"] = counties.geometry.map(lambda geometry: geometry.difference(lakes_union))
continental_counties = counties[~counties["STATEFP"].isin(EXCLUDE_STATE_FIPS)].copy()
continental_counties["GEOID"] = normalize_fips(continental_counties["GEOID"])
continental_states = continental_counties.dissolve(by="STATEFP", as_index=False)

print("Step 9: Plot combined county-selection map and climate distribution figure.")
merged_all = continental_counties.merge(
    categories.loc[categories["in_all_ssurgo"].astype(bool), ["FIPS_code"]],
    left_on="GEOID",
    right_on="FIPS_code",
    how="inner",
)
merged_irrigated = continental_counties.merge(
    categories.loc[categories["mirca_irrigated"].astype(bool), ["FIPS_code"]],
    left_on="GEOID",
    right_on="FIPS_code",
    how="inner",
)
merged_rainfed = continental_counties.merge(
    categories.loc[categories["mirca_rainfed"].astype(bool), ["FIPS_code"]],
    left_on="GEOID",
    right_on="FIPS_code",
    how="inner",
)
merged_usda_i = continental_counties.merge(
    categories.loc[categories["usda_irrigated"].astype(bool), ["FIPS_code"]],
    left_on="GEOID",
    right_on="FIPS_code",
    how="inner",
)
merged_usda_r = continental_counties.merge(
    categories.loc[categories["usda_rainfed"].astype(bool), ["FIPS_code"]],
    left_on="GEOID",
    right_on="FIPS_code",
    how="inner",
)
merged_usda_b = continental_counties.merge(
    categories.loc[categories["usda_both"].astype(bool), ["FIPS_code"]],
    left_on="GEOID",
    right_on="FIPS_code",
    how="inner",
)
merged_missing = continental_counties.merge(
    categories.loc[categories["ssurgo_missing"].astype(bool), ["FIPS_code"]],
    left_on="GEOID",
    right_on="FIPS_code",
    how="inner",
)

fig = plt.figure(figsize=(15, 15), constrained_layout=True)
outer = gridspec.GridSpec(
    2,
    2,
    figure=fig,
    height_ratios=[1, 1],
    width_ratios=[1, 1],
    hspace=0.3,
    wspace=0.3,
)

ax_map = fig.add_subplot(outer[0, :])
continental_counties.plot(ax=ax_map, color="white", edgecolor="black", linewidth=0.1)
continental_states.boundary.plot(ax=ax_map, edgecolor="black", linewidth=0.4)
merged_all.plot(ax=ax_map, color=COLOR_ALL_SSURGO, edgecolor="black", linewidth=0.1)
merged_irrigated.plot(ax=ax_map, color=COLOR_MIRCA_IRRIGATED, edgecolor="black", linewidth=0.1)
merged_rainfed.plot(ax=ax_map, color=COLOR_MIRCA_RAINFED, edgecolor="black", linewidth=0.1)
merged_usda_i.plot(ax=ax_map, color=COLOR_USDA_IRRIGATED, edgecolor="black", linewidth=0.1)
merged_usda_r.plot(ax=ax_map, color=COLOR_USDA_RAINFED, edgecolor="black", linewidth=0.1)
merged_usda_b.plot(ax=ax_map, color=COLOR_USDA_BOTH, edgecolor="black", linewidth=0.1)
merged_missing.plot(ax=ax_map, color="white", edgecolor="black", linewidth=0.1)

white_fips = continental_counties[continental_counties["GEOID"] == "16073"]
white_fips.plot(ax=ax_map, color="white", edgecolor="black", linewidth=0.1, zorder=10)

highlight_rainfed = continental_counties[
    continental_counties["GEOID"].isin(RAINFED_CALIBRATED_FIPS)
]
highlight_irrigated = continental_counties[
    continental_counties["GEOID"].isin(IRRIGATED_CALIBRATED_FIPS)
]
centroids_rain = highlight_rainfed.geometry.centroid
centroids_irr = highlight_irrigated.geometry.centroid
ax_map.scatter(
    centroids_rain.x,
    centroids_rain.y,
    marker=(5, 1),
    s=150,
    color="orangered",
    edgecolor="black",
    linewidth=0.2,
    label="Rainfed",
)
ax_map.scatter(
    centroids_irr.x,
    centroids_irr.y,
    marker=(5, 1),
    s=150,
    color="deepskyblue",
    edgecolor="black",
    linewidth=0.2,
    label="Irrigated",
)
ax_map.set_axis_off()
ax_map.set_xticks([])
ax_map.set_yticks([])
ax_map.set_frame_on(False)

legend_data = [
    ["", "USDA", "MIRCA"],
    ["Irrigated", COLOR_USDA_IRRIGATED, COLOR_MIRCA_IRRIGATED],
    ["Rainfed", COLOR_USDA_RAINFED, COLOR_MIRCA_RAINFED],
    ["Both", COLOR_USDA_BOTH, COLOR_ALL_SSURGO],
]
cell_text = [[str(cell) if not isinstance(cell, tuple) else "" for cell in row] for row in legend_data]
cell_colors = [[cell if isinstance(cell, tuple) else "white" for cell in row] for row in legend_data]

ax_ins = fig.add_axes([0.63, 0.47, 0.35, 0.35])
ax_ins.axis("off")
table = ax_ins.table(
    cellText=cell_text,
    cellColours=cell_colors,
    cellLoc="center",
    loc="center",
    colWidths=[0.35, 0.3, 0.3],
)
table.auto_set_font_size(False)
table.set_fontsize(12)
table.scale(0.45, 4)
for cell in table.get_celld().values():
    cell.set_linewidth(0)

inner_irrigated = gridspec.GridSpecFromSubplotSpec(
    2,
    2,
    subplot_spec=outer[1, 0],
    height_ratios=[1, 4],
    width_ratios=[4, 1],
    hspace=0.05,
    wspace=0.05,
)
ax_i_scatter = fig.add_subplot(inner_irrigated[1, 0])
ax_i_top = fig.add_subplot(inner_irrigated[0, 0], sharex=ax_i_scatter)
ax_i_right = fig.add_subplot(inner_irrigated[1, 1], sharey=ax_i_scatter)

temps = irrigated_plot_data["avg_daily_mean_temperature"]
precip = irrigated_plot_data["avg_precipitation"]
temp_percentiles = np.percentile(temps.dropna(), [20, 40, 60, 80])
precip_percentiles = np.percentile(precip.dropna(), [20, 40, 60, 80])
calibrated = irrigated_plot_data["is_calibrated"].astype(bool)

ax_i_scatter.scatter(temps, precip, s=50, color=COLOR_USDA_IRRIGATED, alpha=0.7)
ax_i_scatter.scatter(
    temps[calibrated],
    precip[calibrated],
    s=80,
    color="deepskyblue",
    edgecolor="black",
    linewidth=0.4,
    zorder=5,
)
ax_i_scatter.set_xlabel("Average Temperature (°C)", fontsize=15)
ax_i_scatter.set_ylabel("Total Precipitation (mm)", fontsize=15)
ax_i_scatter.tick_params(labelsize=13)
ax_i_scatter.set_xticks(np.arange(10, 31, 5))
ax_i_scatter.set_xlim(10, 30)
ax_i_scatter.set_ylim(0, 900)
ax_i_scatter.set_box_aspect(1)
for value in temp_percentiles:
    ax_i_scatter.axvline(value, color="gray", linestyle="-", linewidth=1)
for value in precip_percentiles:
    ax_i_scatter.axhline(value, color="gray", linestyle="-", linewidth=1)

sorted_temp = np.sort(temps.dropna())
cum_temp = np.arange(1, len(sorted_temp) + 1)
ax_i_top.plot(sorted_temp, cum_temp, marker=".", linestyle="-")
ax_i_top.set_title("CDF", fontsize=15)
for value in temp_percentiles:
    ax_i_top.axvline(value, color="gray", linestyle="--", linewidth=1)
ax_i_top.set_xlim(ax_i_scatter.get_xlim())
ax_i_top.set_ylim(0, 200)
ax_i_top.set_yticks([100, 200])
ax_i_top.tick_params(labelsize=13)
plt.setp(ax_i_top.get_xticklabels(), visible=False)

sorted_precip = np.sort(precip.dropna())
cum_precip = np.arange(1, len(sorted_precip) + 1)
ax_i_right.plot(cum_precip, sorted_precip, marker=".", linestyle="-")
ax_i_right.text(
    1.05,
    0.5,
    "CDF",
    transform=ax_i_right.transAxes,
    rotation=270,
    va="center",
    ha="left",
    fontsize=15,
)
for value in precip_percentiles:
    ax_i_right.axhline(value, color="gray", linestyle="--", linewidth=1)
ax_i_right.set_xlim(0, 200)
ax_i_right.set_xticks([100, 200])
ax_i_right.set_ylim(ax_i_scatter.get_ylim())
ax_i_right.tick_params(labelsize=13)
plt.setp(ax_i_right.get_yticklabels(), visible=False)
ax_i_scatter.set_title("Irrigated Counties", fontsize=20, pad=10)

inner_rainfed = gridspec.GridSpecFromSubplotSpec(
    2,
    2,
    subplot_spec=outer[1, 1],
    height_ratios=[1, 4],
    width_ratios=[4, 1],
    hspace=0.05,
    wspace=0.05,
)
ax_r_scatter = fig.add_subplot(inner_rainfed[1, 0])
ax_r_top = fig.add_subplot(inner_rainfed[0, 0], sharex=ax_r_scatter)
ax_r_right = fig.add_subplot(inner_rainfed[1, 1], sharey=ax_r_scatter)

temps = rainfed_plot_data["avg_daily_mean_temperature"]
precip = rainfed_plot_data["avg_precipitation"]
temp_percentiles = np.percentile(temps.dropna(), [20, 40, 60, 80])
precip_percentiles = np.percentile(precip.dropna(), [20, 40, 60, 80])
calibrated = rainfed_plot_data["is_calibrated"].astype(bool)

ax_r_scatter.scatter(temps, precip, s=50, color=COLOR_USDA_RAINFED, alpha=0.7)
ax_r_scatter.scatter(
    temps[calibrated],
    precip[calibrated],
    s=80,
    color="orangered",
    edgecolor="black",
    linewidth=0.4,
    zorder=5,
)
ax_r_scatter.set_xlabel("Average Temperature (°C)", fontsize=15)
ax_r_scatter.set_ylabel("Total Precipitation (mm)", fontsize=15)
ax_r_scatter.tick_params(labelsize=13)
ax_r_scatter.set_xticks(np.arange(10, 31, 5))
ax_r_scatter.set_xlim(10, 30)
ax_r_scatter.set_ylim(0, 900)
ax_r_scatter.set_box_aspect(1)
for value in temp_percentiles:
    ax_r_scatter.axvline(value, color="gray", linestyle="-", linewidth=1)
for value in precip_percentiles:
    ax_r_scatter.axhline(value, color="gray", linestyle="-", linewidth=1)

sorted_temp = np.sort(temps.dropna())
cum_temp = np.arange(1, len(sorted_temp) + 1)
ax_r_top.plot(sorted_temp, cum_temp, marker=".", linestyle="-")
ax_r_top.set_title("CDF", fontsize=15)
for value in temp_percentiles:
    ax_r_top.axvline(value, color="gray", linestyle="--", linewidth=1)
ax_r_top.set_xlim(ax_r_scatter.get_xlim())
ax_r_top.set_ylim(0, 1500)
ax_r_top.set_yticks([750, 1500])
ax_r_top.tick_params(labelsize=13)
plt.setp(ax_r_top.get_xticklabels(), visible=False)

sorted_precip = np.sort(precip.dropna())
cum_precip = np.arange(1, len(sorted_precip) + 1)
ax_r_right.plot(cum_precip, sorted_precip, marker=".", linestyle="-")
ax_r_right.text(
    1.05,
    0.5,
    "CDF",
    transform=ax_r_right.transAxes,
    rotation=270,
    va="center",
    ha="left",
    fontsize=15,
)
for value in precip_percentiles:
    ax_r_right.axhline(value, color="gray", linestyle="--", linewidth=1)
ax_r_right.set_xlim(0, 1500)
ax_r_right.set_xticks([750, 1500])
ax_r_right.set_ylim(ax_r_scatter.get_ylim())
ax_r_right.tick_params(labelsize=13)
plt.setp(ax_r_right.get_yticklabels(), visible=False)
ax_r_scatter.set_title("Rainfed Counties", fontsize=20, pad=10)

fig.canvas.draw()
fig.set_constrained_layout(False)
for scatter_ax, top_ax, right_ax in [
    (ax_i_scatter, ax_i_top, ax_i_right),
    (ax_r_scatter, ax_r_top, ax_r_right),
]:
    scatter_position = scatter_ax.get_position()
    top_position = top_ax.get_position()
    right_position = right_ax.get_position()
    top_ax.set_position(
        [
            scatter_position.x0,
            top_position.y0,
            scatter_position.width,
            top_position.height,
        ]
    )
    right_ax.set_position(
        [
            right_position.x0,
            scatter_position.y0,
            right_position.width,
            scatter_position.height,
        ]
    )
fig.canvas.draw()
fig.savefig(COMBINED_MAP_OUTPUT_PATH, bbox_inches="tight", dpi=DPI_PNG)
plt.close(fig)
output_paths["Combined_map_distribution_updated_color"] = COMBINED_MAP_OUTPUT_PATH

print("Step 10: Plot irrigated and rainfed 3-by-3 region maps.")
figure_jobs = [
    (
        irrigated_plot_data,
        "Irrigated Counties by Temperature-Precipitation Region\n"
        f"(Production Value in BU){START_BOUND}-{END_BOUND}",
        FIGURE_OUTPUT_DIR / f"Counties_Irrigated_{START_BOUND}_{END_BOUND}_subplot_colorbars.pdf",
    ),
    (
        rainfed_plot_data,
        "Rainfed Counties by Temperature-Precipitation Region\n"
        f"(Production Value in BU){START_BOUND}-{END_BOUND}",
        FIGURE_OUTPUT_DIR / f"Counties_Rainfed_{START_BOUND}_{END_BOUND}_subplot_colorbars.pdf",
    ),
]

for plot_data, title, output_path in figure_jobs:
    fig, axes = plt.subplots(3, 3, figsize=(20, 16))
    fig.subplots_adjust(
        left=0.02,
        right=0.98,
        top=0.90,
        bottom=0.08,
        wspace=0.02,
        hspace=0.28,
    )

    for index, region in enumerate(REGIONS):
        ax = axes[index // 3, index % 3]
        continental_states.plot(ax=ax, color="white", edgecolor="black", linewidth=0.5)

        region_data = plot_data[plot_data["region"] == region]
        if not region_data.empty:
            gdf_region = continental_counties.merge(
                region_data[["FIPS_code", "production_value"]],
                left_on="GEOID",
                right_on="FIPS_code",
                how="inner",
            )
            production = gdf_region["production_value"].dropna()

            if len(gdf_region) == 1:
                gdf_region.plot(ax=ax, color=SINGLE_COUNTY_COLOR, edgecolor="black", linewidth=0.1)
                value = float(production.iloc[0]) if not production.empty else float("nan")
                span = max(abs(value) * 0.05, 1.0) if not pd.isna(value) else 1.0
                norm = colors.Normalize(vmin=value - span, vmax=value + span) if not pd.isna(value) else (
                    colors.Normalize(vmin=0.0, vmax=1.0)
                )
                ticks = [value] if not pd.isna(value) else [0.0, 1.0]
                cmap = colors.ListedColormap([SINGLE_COUNTY_COLOR])
            else:
                vmin = float(production.min())
                vmax = float(production.max())
                if vmin == vmax:
                    span = max(abs(vmin) * 0.05, 1.0)
                    norm = colors.Normalize(vmin=vmin - span, vmax=vmin + span)
                    ticks = [vmin]
                else:
                    norm = colors.Normalize(vmin=vmin, vmax=vmax)
                    ticks = [vmin, vmax]
                cmap = plt.get_cmap("YlOrRd")
                gdf_region.plot(
                    ax=ax,
                    column="production_value",
                    cmap=cmap,
                    norm=norm,
                    edgecolor="black",
                    linewidth=0.1,
                )

            bbox = ax.get_position()
            cbar_width = bbox.width * COLORBAR_WIDTH_FRACTION
            cbar_x = bbox.x0 + (bbox.width - cbar_width) / 2
            cbar_y = bbox.y0 - COLORBAR_Y_OFFSET
            cax = ax.figure.add_axes([cbar_x, cbar_y, cbar_width, COLORBAR_HEIGHT])
            sm = cm.ScalarMappable(cmap=cmap, norm=norm)
            sm.set_array([])
            colorbar = ax.figure.colorbar(sm, cax=cax, orientation="horizontal", ticks=ticks)
            colorbar.ax.tick_params(labelsize=COLORBAR_TICK_FONTSIZE, length=2, pad=1)
            colorbar.ax.set_xticklabels([format_tick(tick) for tick in ticks])
            colorbar.set_label(COLORBAR_LABEL, fontsize=COLORBAR_LABEL_FONTSIZE, labelpad=2)
            colorbar.outline.set_linewidth(0.3)

        ax.set_title(region, fontsize=REGION_TITLE_FONTSIZE)
        ax.axis("off")

    plt.suptitle(title, fontsize=SUPTITLE_FONTSIZE)
    png_output_path = output_path.with_suffix(".png")
    fig.savefig(output_path, dpi=DPI_PDF, bbox_inches="tight")
    fig.savefig(png_output_path, dpi=DPI_PNG, bbox_inches="tight")
    plt.close(fig)
    output_paths[output_path.stem] = output_path
    output_paths[png_output_path.stem] = png_output_path

print("Step 11: Finished. Output files:")
for name, path in output_paths.items():
    print(f"{name}: {path}")
