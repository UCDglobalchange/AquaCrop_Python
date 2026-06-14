import xarray as xr
import geopandas as gpd
import rioxarray
import salem
import numpy as np
import seaborn as sns
import pandas as pd
import os

## Plot Moving Average and Anomaly
import os
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# 0. Configuration
GGCMI_models = [
    'CGMS-WOFOST','CLM-Crop','EPIC-Boku','EPIC-IIASA','EPIC-TAMU',
    'GEPIC','LPJ-GUESS','LPJmL','ORCHIDEE-crop','PEGASUS',
    'pDSSAT','PEPIC','pAPSIM','PRYSBI2'
]
base1_dir  = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input'
sim2_dir   = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input'
area_path  = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input/MIRCA_Corn_Area_Growing_Season.nc'
fao_path   = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input/FAO_STAT.csv'
years      = np.arange(1980, 2010)
n_years    = len(years)

# 1. Load national area & FAO yield
ds_area       = xr.open_dataset(area_path)
national_area = ds_area["total_growing_area"].sum(dim=["lat","lon"]).values
fao_df        = pd.read_csv(fao_path)
FAO           = fao_df.loc[fao_df.Element=='Yield','Value'].values / 1000  # t/ha

# 2. Helper for 5‑yr moving mean & anomaly
def compute_anomalies(arr):
    n  = len(arr)
    ma = np.zeros(n)
    for i in range(n):
        s = max(0, i-2)
        e = min(n-1, i+2)
        ma[i] = np.nanmean(arr[s:e+1])
    return ma, arr - ma

# 3. Experiment ↔ filename suffix
exp_suffix = {'fullharm':'FullHarm','harmnon':'Harmnon'}
experiments = ['fullharm','harmnon']

# 4. Color mapping (consistent across experiments)
all_models   = ['FAO','AquaCrop'] + GGCMI_models
cmap         = plt.get_cmap('tab20', len(all_models))
model_colors = {m: cmap(i) for i, m in enumerate(all_models)}
model_colors['FAO']      = 'blue'
model_colors['AquaCrop'] = 'red'
model_colors['EPIC-IIASA'] = 'peachpuff'



# 5. Build legend handles once, from the full list
legend_handles = [
    Line2D([0],[0],
           color=model_colors[m],
           lw=2 if m in ['FAO','AquaCrop'] else 1,
           alpha=1 if m in ['FAO','AquaCrop'] else 0.8,
           label=m)
    for m in all_models
]

# 6. Load & compute time series for each experiment
all_results = {}
for exp in experiments:
    yields = {'FAO': FAO}

    # AquaCrop for this exp
    sfx   = exp_suffix[exp]
    fn_ac = f"AquaCrop_GGCMI_Gridded_Production_{sfx}_HWSD_newPar2.nc"
    ds_ac = xr.open_dataset(os.path.join(sim2_dir, fn_ac), decode_times=False)
    ac_ts = ds_ac["Production"].sum(dim=["lat","lon"]).values[:n_years] / national_area
    yields['AquaCrop'] = ac_ts

    # GGCMI models
    for m in GGCMI_models:
        fn = os.path.join(base1_dir, f"{m}_{exp}GGCMI_Gridded_Production.nc")
        if not os.path.isfile(fn):
            print('not found'+fn)
            continue
        ds = xr.open_dataset(fn, decode_times=False)
        ts = ds["total_production"].sum(dim=["lat","lon"]).values[:n_years] / national_area
        if m == 'CLM-Crop' and exp == 'fullharm':
            missing_index = np.where(ts==0)
            ts[missing_index] = np.mean((ts[missing_index[0]-2], ts[missing_index[0]-1], ts[missing_index[0]+1], ts[missing_index[0]+2])) ## CLM-Crop fullharm has a missing data
        yields[m] = ts
            

    # build DataFrame & compute MA + anomalies
    df = pd.DataFrame({'Year': years})
    for m, ts in yields.items():
        df[m] = ts
        df[f"{m}_MA"], df[f"{m}_Anom"] = compute_anomalies(ts)
    all_results[exp] = df

# 7a. Plot 5‑yr MA: 3 rows × 1 column, one legend below
fig, axes = plt.subplots(2, 1, figsize=(12, 10), sharex=True, sharey=True)
for ax, exp in zip(axes, experiments):
    df = all_results[exp]
    exp_models = [c for c in df.columns
                  if c not in ('Year',)
                  and not c.endswith('_MA')
                  and not c.endswith('_Anom')]
    for m in exp_models:
        lw    = 2 if m in ['FAO','AquaCrop'] else 1
        alpha = 1 if m in ['FAO','AquaCrop'] else 0.9
        ax.plot(df.Year, df[f"{m}_MA"],
                color=model_colors[m],
                linewidth=lw,
                alpha=alpha)
    ax.set_title(f"{exp}", fontsize = 23)
    ax.set_ylabel("Yield (t/ha)", fontsize = 20 )
    ax.grid(False)
    ax.tick_params(axis='x', labelsize=18)  
    ax.tick_params(axis='y', labelsize=18)
axes[-1].set_xlabel("Year", fontsize = 20)
# single legend to the right of the entire figure
leg1 = fig.legend(
    handles=legend_handles,
    ncol=1,
    bbox_to_anchor=(1.02, 0.5),  # x‐offset just outside axes, y‐centered
    loc='center left',
    frameon=False,
    fontsize = 18
)
for lh in leg1.legend_handles:
    lh.set_linewidth(3)   
plt.tight_layout()
plt.savefig('MA_time_series.png',bbox_inches='tight', dpi=300,pad_inches=0.1)
plt.savefig('MA_time_series.pdf',bbox_inches='tight',dpi=300,pad_inches=0.1)
plt.show()

# 7b. Plot anomalies: 3 rows × 1 column, one legend below
fig, axes = plt.subplots(2, 1, figsize=(12, 10), sharex=True, sharey=True)
for ax, exp in zip(axes, experiments):
    df = all_results[exp]
    exp_models = [c for c in df.columns
                  if c not in ('Year',)
                  and not c.endswith('_MA')
                  and not c.endswith('_Anom')]
    for m in exp_models:
        lw    = 2 if m in ['FAO','AquaCrop'] else 1
        alpha = 1 if m in ['FAO','AquaCrop'] else 0.9
        ax.plot(df.Year, df[f"{m}_Anom"],
                color=model_colors[m],
                linewidth=lw,
                alpha=alpha)
    ax.axhline(0, color='k', linestyle='--')
    ax.set_title(f"{exp}", fontsize = 23)
    ax.set_ylabel("Yield Anomaly (t/ha)", fontsize = 20 )
    ax.tick_params(axis='x', labelsize=18)  
    ax.tick_params(axis='y', labelsize=18)
    ax.grid(False)
axes[-1].set_xlabel("Year", fontsize = 20)
ax.tick_params(axis='x', labelsize=18)  
ax.tick_params(axis='y', labelsize=18)

# single legend to the right of the entire figure
leg2=fig.legend(
    handles=legend_handles,
    ncol=1,
    bbox_to_anchor=(1.02, 0.5),  # x‐offset just outside axes, y‐centered
    loc='center left',
    frameon=False,
    fontsize = 18
)
for lh in leg2.legend_handles:
    lh.set_linewidth(3)   
# leave space on the right for the legend
plt.tight_layout()
plt.savefig('Anomaly_time_series.pdf',bbox_inches='tight', dpi=300,pad_inches=0.1)
plt.savefig('Anomaly_time_series.png',bbox_inches='tight',dpi=300,pad_inches=0.1)
plt.show()




## Plot mean bias and detrended R
import os
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from sklearn.metrics import mean_squared_error

# existing lists & paths
GGCMI_models = [
    'CGMS-WOFOST','CLM-Crop','EPIC-Boku','EPIC-IIASA','EPIC-TAMU',
    'GEPIC','LPJ-GUESS','LPJmL','ORCHIDEE-crop','PEGASUS',
    'pDSSAT','PEPIC','pAPSIM','PRYSBI2'
]

base1_dir  = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input'
sim2_dir   = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input'
area_path  = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input/MIRCA_Corn_Area_Growing_Season.nc'
fao_path   = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input/FAO_STAT.csv'
years      = np.arange(1980, 2010)
n_years    = len(years)

def compute_anomalies(arr):
    n = len(arr)
    ma = np.zeros(n)
    for i in range(n):
        s = max(0, i - 2)
        e = min(n - 1, i + 2)
        ma[i] = np.nanmean(arr[s:e+1])
    return ma, arr - ma

# load national area
ds_area       = xr.open_dataset(area_path)
national_area = ds_area["total_growing_area"].sum(dim=["lat","lon"]).values

# load FAO
fao_df      = pd.read_csv(fao_path)
FAO         = fao_df.loc[fao_df.Element=='Yield', 'Value'].values / 1000
_, FAO_anom = compute_anomalies(FAO)

# mapping from our lowercase exp names to the AquaCrop file suffix
exp_suffix = {
    'default':  'Default',
    'harmnon':  'Harmnon',
    'fullharm': 'FullHarm'
}

# plotting setup
experiments      = ['default', 'harmnon', 'fullharm']
marker_map       = {'default':'D', 'harmnon':'^', 'fullharm':'v'}
all_models       = ['FAO','AquaCrop'] + GGCMI_models

cmap         = plt.get_cmap('tab20', len(all_models))
colors           = {m: cmap(i/len(all_models)) for i, m in enumerate(all_models)}
colors['FAO']      = 'blue'
colors['AquaCrop'] = 'red'
colors['EPIC-IIASA'] = 'peachpuff'

fig, ax = plt.subplots(figsize=(12,6))
plotted_models      = set()
plotted_experiments = set()
statistics_sum = []
for exp in experiments:
    yields = {}
    anoms  = {}

    # ——— load experiment‐specific AquaCrop ———
    sfx   = exp_suffix[exp]
    ac_fn = f"AquaCrop_GGCMI_Gridded_Production_{sfx}_HWSD_newPar2.nc"
    ac_fp = os.path.join(sim2_dir, ac_fn)
    if exp != 'default' and os.path.isfile(ac_fp):
        ds_ac = xr.open_dataset(ac_fp, decode_times=False)
        prod  = ds_ac["Production"].sum(dim=["lat","lon"]).values[:n_years]
        ac_y  = prod / national_area
        yields['AquaCrop']     = ac_y
        _, anoms['AquaCrop']   = compute_anomalies(ac_y)
    else:
        print(f"[info] Skipping AquaCrop for experiment '{exp}' (no run/file).")


    # load each GGCMI model as before
    for model in GGCMI_models:
        fn = os.path.join(base1_dir, f"{model}_{exp}GGCMI_Gridded_Production.nc")
        if not os.path.isfile(fn):
            print('not found'+fn)
            continue
        ds   = xr.open_dataset(fn, decode_times=False)
        prod = ds["total_production"].sum(dim=["lat","lon"]).values[:n_years]
        yld  = prod / national_area
        if model == 'CLM-Crop' and exp == 'fullharm':
            missing_index = np.where(yld==0)
            yld[missing_index] = np.mean((yld[missing_index[0]-2], yld[missing_index[0]-1], yld[missing_index[0]+1], yld[missing_index[0]+2])) ## CLM-Crop fullharm has a missing data
        yields[model]       = yld
        _, anoms[model]     = compute_anomalies(yld)

    # scatter‐plot bias vs. anomaly r for this experiment
    for model, yld in yields.items():
        bias = np.mean(yld - FAO)
        r    = np.corrcoef(anoms[model], FAO_anom)[0,1]
        rmse = mean_squared_error(FAO, yld)
        print('bias '+str(model)+str(exp)+'_'+str(bias))
        print('r '+str(model)+str(exp)+'_'+str(r))
        statistics_sum.append({
            'model': model,
            'experiment': exp,
            'bias': bias,
            'r': r,
            'rmse': rmse
        })
        edge = 'k' if model == 'AquaCrop' else 'none'
        ax.scatter(
            r, bias,
            marker=marker_map[exp],
            color=colors[model],
            s=80,
            edgecolor=edge,      # only outlines AquaCrop
            linewidth=1.2
        )
        plotted_models.add(model)
        plotted_experiments.add(exp)
df_statistics_sum = pd.DataFrame(statistics_sum)
ax.grid(False)
ax.set_xlim(-0.4, 1.0)
ax.set_ylim(-6, 8)

# legend for models — preserve the GGCMI_models order (with AquaCrop first)
model_handles = [
    Line2D([0],[0],
           marker='o',
           color='w',
           markerfacecolor=colors[m],
           markersize=8,
           label=m)
    for m in all_models[1:]
]
# legend for experiments
exp_order = ['default', 'harmnon', 'fullharm']
exp_handles = [
    Line2D([0],[0],
           marker=marker_map[exp],
           color='k',
           linestyle='',
           markersize=8,
           label=exp)
    for exp in exp_order
]

leg1 = ax.legend(handles=exp_handles,
                 bbox_to_anchor=(1.001, 0.15),
                 loc='upper left',
                  fontsize =13,
                 frameon=False)
leg2 = ax.legend(handles=model_handles,
                 bbox_to_anchor=(1, 1.05),
                 loc='upper left',
                 fontsize =13,
                 frameon=False)
ax.tick_params(axis='x', labelsize=18)  
ax.tick_params(axis='y', labelsize=18)
ax.add_artist(leg1)

ax.set_xlabel('Correlation Coefficient', fontsize = 20)
ax.set_ylabel('Mean Bias (t/ha)', fontsize = 20)
plt.tight_layout()
plt.savefig('Scatter_cor_bias.png', dpi=300)
plt.savefig('Scatter_cor_bias.pdf', dpi=300)
plt.show()



## Code to aggregrate 0.5 degree AquaCrop and pDSSAT to state level and compare with USDA state level yield
## Aggregate to STATE
import shapely.vectorized

shapefile_path = '/group/moniergrp/shqwu/CORN_county/US_state_shapefile/cb_2018_us_state_500k.shp'

gdf = gpd.read_file(shapefile_path)

# Exclude non-continental regions: Alaska ('02'), Hawaii ('15'), and Puerto Rico ('72')
gdf = gdf[~gdf['STATEFP'].isin(['02', '15', '60', '66', '69', '72', '78'])]
# ----- Step 4. Create a FIPS-to-state name mapping for continental US -----
state_fips = {
    '01': 'Alabama',    '04': 'Arizona',     '05': 'Arkansas', 
    '06': 'California',  '08': 'Colorado',    '09': 'Connecticut', 
    '10': 'Delaware',    '11': 'District of Columbia', '12': 'Florida', 
    '13': 'Georgia',     '17': 'Illinois',    '18': 'Indiana', 
    '19': 'Iowa',        '20': 'Kansas',      '21': 'Kentucky', 
    '22': 'Louisiana',   '23': 'Maine',       '24': 'Maryland', 
    '25': 'Massachusetts','26': 'Michigan',   '27': 'Minnesota', 
    '28': 'Mississippi', '29': 'Missouri',    '30': 'Montana', 
    '31': 'Nebraska',    '32': 'Nevada',      '33': 'New Hampshire', 
    '34': 'New Jersey',  '35': 'New Mexico',  '36': 'New York', 
    '37': 'North Carolina', '38': 'North Dakota', '39': 'Ohio', 
    '40': 'Oklahoma',    '41': 'Oregon',      '42': 'Pennsylvania', 
    '44': 'Rhode Island','45': 'South Carolina', '46': 'South Dakota', 
    '47': 'Tennessee',   '48': 'Texas',       '49': 'Utah', 
    '50': 'Vermont',     '51': 'Virginia',    '53': 'Washington', 
    '54': 'West Virginia','55': 'Wisconsin',  '56': 'Wyoming'
}

# ----- Step 5. Compute zonal statistics without rasterstats -----

import numpy as np
import pandas as pd
import shapely.vectorized

def Aggregate_Gridded_to_State(
    ds,
    gdf,
    method: str,
    variable_name: str,
    time_variable: str = "time"
):

    da = ds[variable_name]  # e.g. dims = (time_variable, "lat", "lon") or ("lat", "lon")

    # 1) Subset to continental US on lat/lon
    if "lat" in da.dims and "lon" in da.dims:
        if da.lat[0] > da.lat[-1]:
            da_us = da.sel(lon=slice(-125, -66), lat=slice(50, 24))
        else:
            da_us = da.sel(lon=slice(-125, -66), lat=slice(24, 50))
    else:
        raise ValueError(f"'{variable_name}' must have dims including 'lat' and 'lon'.")

    # 2) Build 2D lon/lat grids once
    lats = da_us.lat.values   # shape = (nlat,)
    lons = da_us.lon.values   # shape = (nlon,)
    lon2d, lat2d = np.meshgrid(lons, lats)  # both shape = (nlat, nlon)

    results = []

    # 3) Determine if there's a time dimension by the given name
    has_time = (time_variable in da_us.dims)

    if has_time:
        # 4) Loop over each timestamp
        for t in da_us[time_variable].values:
            # Extract 2D data for this time step
            da_t = da_us.sel({time_variable: t}).values  # shape = (nlat, nlon)

            # 5) Loop over each county polygon
            for idx, row in gdf.iterrows():
                state_name     = row["NAME"]
                geoid           = row["GEOID"]
                polygon         = row["geometry"]

                # 6) Raster mask: True for cells inside this polygon
                mask = shapely.vectorized.contains(polygon, lon2d, lat2d)

                # 7) Extract values for those grid cells
                values = da_t[mask]

                # 8) Sum / Mean ignoring NaNs
                if method == 'sum':
                    if values.size > 0:
                        aggregate_value = np.nansum(values)
                    else:
                        aggregate_value = np.nan
                elif method == 'mean':
                    if values.size > 0:
                        aggregate_value = np.nanmean(values)
                    else:
                        aggregate_value = np.nan
                    

                results.append({
                    time_variable:      t,
                    "geoid":            geoid,
                    "state":            state_name,
                    variable_name:      aggregate_value
                })

    else:
        # 9) No time dimension → single 2D snapshot
        da_2d = da_us.values  # shape = (nlat, nlon)
        for idx, row in gdf.iterrows():
            state_name     = row["NAME"]
            geoid           = row["GEOID"]
            polygon         = row["geometry"]

            mask = shapely.vectorized.contains(polygon, lon2d, lat2d)
            values = da_2d[mask]

            if method == 'sum':
                if values.size > 0:
                    aggregate_value = np.nansum(values)
                else:
                    aggregate_value = np.nan
            elif method == 'mean':
                if values.size > 0:
                    aggregate_value = np.nanmean(values)
                else:
                    aggregate_value = np.nan
                    
            results.append({
                "geoid":            geoid,
                "state":            state_name,
                variable_name:      aggregate_value
            })

    # 10) Return DataFrame
    df = pd.DataFrame(results)
    return df


## Code to load County and State
file_path = '/group/moniergrp/shqwu/CORN_county/'
state_list = [
    'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA', 
    'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD', 
    'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 
    'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC', 
    'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY'
]

## County
dataframes_sum = []
    
for state in state_list:
    filename = f'Corn_Yield_{state}_state.csv'
    full_path = os.path.join(file_path, filename)
    
    try:
        df = pd.read_csv(full_path)
        df['State'] = state
        dataframes_sum.append(df)
    except pd.errors.EmptyDataError:
        print(f"EmptyDataError: {filename} is empty, skipping.")
    except FileNotFoundError:
        print(f"EmptyDataError: {filename} is not available, skipping.")
# Concatenate all the dataframes into one
National_Corn = pd.concat(dataframes_sum, ignore_index=True)
National_Corn['county_fips_code'] = (
    National_Corn['state_fips_code'].astype(str).str.zfill(2) +
    National_Corn['county_code'].astype(str).str.zfill(3)
)

# Step 1. Filter National_Corn by production practice and yield description.
df_filtered = National_Corn[
    (National_Corn['prodn_practice_desc'] == 'ALL PRODUCTION PRACTICES') &
    (National_Corn['short_desc'] == 'CORN, GRAIN - YIELD, MEASURED IN BU / ACRE')
]

# Step 2. Keep only years between 1980 and 2009 (inclusive)
start_bound = 1980
end_bound = 2009
USDA_df_filtered = df_filtered[(df_filtered['year'] >= start_bound) & (df_filtered['year'] <= end_bound)]
USDA_df_filtered = USDA_df_filtered[USDA_df_filtered['county_name'] != 'OTHER (COMBINED) COUNTIES']

def has_20_consecutive(years, window=20, start_bound=start_bound, end_bound=end_bound):
    years_set = set(years)
    for s in range(start_bound, end_bound - window + 2):
        if set(range(s, s + window)).issubset(years_set):
            return True
    return False
mask = USDA_df_filtered.groupby('county_fips_code')['year'] \
    .transform(lambda yrs: has_20_consecutive(yrs, window=30,
                                              start_bound=1980,
                                              end_bound=2009))
USDA_df_filtered = USDA_df_filtered[mask].copy()



## State
dataframes_sum = []
    
for state in state_list:
    filename = f'Corn_Yield_{state}_state.csv'
    full_path = os.path.join(file_path, filename)
    
    try:
        df = pd.read_csv(full_path)
        df['State'] = state
        dataframes_sum.append(df)
    except pd.errors.EmptyDataError:
        print(f"EmptyDataError: {filename} is empty, skipping.")
    except FileNotFoundError:
        print(f"EmptyDataError: {filename} is not available, skipping.")
# Concatenate all the dataframes into one
National_Corn = pd.concat(dataframes_sum, ignore_index=True)
National_Corn['state_fips_code'] =  National_Corn['state_fips_code'].astype(str).str.zfill(2)

# Step 1. Filter National_Corn by production practice and yield description.
df_filtered_state = National_Corn[
    (National_Corn['prodn_practice_desc'] == 'ALL PRODUCTION PRACTICES') &
    (National_Corn['short_desc'] == 'CORN, GRAIN - YIELD, MEASURED IN BU / ACRE')&
    (National_Corn['reference_period_desc'] == 'YEAR')
]

# Step 2. Keep only years between 1980 and 2009 (inclusive)
start_bound = 1980
end_bound = 2009
USDA_df_filtered_state = df_filtered_state[(df_filtered_state['year'] >= start_bound) & (df_filtered_state['year'] <= end_bound)]

mask = USDA_df_filtered_state.groupby('state_fips_code')['year'] \
    .transform(lambda yrs: has_20_consecutive(yrs, window=30,
                                              start_bound=1980,
                                              end_bound=2009))
USDA_df_filtered_state = USDA_df_filtered_state[mask].copy()


results = []
for state_fips in USDA_df_filtered_state['state_fips_code'].unique():
    USDA_per_state = (USDA_df_filtered_state[USDA_df_filtered_state['state_fips_code']==state_fips]['Value'].values[::-1]).astype(float) * 62.77 / 1000
    years = np.arange(1980, 2010)
    for i, yr in enumerate(years):
        results.append({
            'geoid':    state_fips,             
            'year':     int(yr),
            'yield_t_ha':     float(USDA_per_state[i])
        })
USDA_STATE_yield =  pd.DataFrame(results)



# --- user‐specific paths & lists ---
shapefile_path = '/group/moniergrp/shqwu/CORN_county/US_state_shapefile/cb_2018_us_state_500k.shp'
area_path      = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input/MIRCA_Corn_Area_Growing_Season.nc'
base1_dir      = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input'
sim2_dir       = '/group/moniergrp/shqwu/AquaCrop_manuscript/GGCMI_evaluation_input'

GGCMI_models = [
    'CGMS-WOFOST','CLM-Crop','EPIC-Boku','EPIC-IIASA','EPIC-TAMU',
    'GEPIC','LPJ-GUESS','LPJmL','ORCHIDEE-crop','PEGASUS',
    'pDSSAT','PEPIC','PRYSBI2','pAPSIM', 
]
experiments = ['default','fullharm','harmnon']
exp_suffix = {'default':'Default','fullharm':'FullHarm','harmnon':'Harmnon'}

# --- 2) compute state‐level MIRCA area ---
ds_area = xr.open_dataset(area_path)
state_area_df = Aggregate_Gridded_to_State(
    ds_area, gdf, method='sum', variable_name='total_growing_area'
)
# keep only geoid & area
state_area_df = state_area_df[['geoid','state','total_growing_area']]

# --- 3) loop models & experiments, build state‐level yields ---
all_dfs = []
for exp in experiments:
    sfx   = exp_suffix[exp]
    # determine which “models” to run this exp for
    run_models = GGCMI_models.copy()
    run_models.insert(0, 'AquaCrop')
    for model in run_models:
        # open the right dataset & var name
        if model=='AquaCrop':
            fn  = os.path.join(sim2_dir, f"AquaCrop_GGCMI_Gridded_Production_{sfx}_HWSD_newPar2.nc")
            var = 'Production'
            if not os.path.isfile(fn):
                continue
        else:
            fn  = os.path.join(base1_dir, f"{model}_{exp}GGCMI_Gridded_Production.nc")
            var = 'total_production'
            if not os.path.isfile(fn):
                continue

        ds = xr.open_dataset(fn, decode_times=False)
        df_prod = Aggregate_Gridded_to_State(ds, gdf,
                                            method='sum',
                                            variable_name=var,
                                            time_variable='time')
        # rename & merge area
        df_prod = df_prod.rename(columns={var:'production'})
        if model == 'CLM-Crop' and exp == 'fullharm': ## fill in the missing data of CLM-crop fullharm at 1998
            missing_index_neighbors = [17, 18, 20, 21]
            mean_by_geoid = (
                df_prod[df_prod['time'].isin(missing_index_neighbors)]
                .groupby('geoid')['production']
                .mean()
            )
            mask_missing = df_prod['time'] == 19
            df_prod.loc[mask_missing, 'production'] = df_prod.loc[mask_missing, 'geoid'].map(mean_by_geoid)
        
        df = df_prod.merge(state_area_df,
             on=['geoid','state'],
             how='left')
        df = df[df['time'] != 31]
        # compute yield
        df['yield_t_ha'] = (df['production'] / df['total_growing_area'])
        df['model']      = model
        df['experiment'] = exp
        all_dfs.append(df[['time','geoid','state','model','experiment','yield_t_ha']])

# concatenate
state_yield_df = pd.concat(all_dfs, ignore_index=True)
# if you prefer calling “time” → “year”:
state_yield_df = state_yield_df.rename(columns={'time':'year'})

valid_geoids = USDA_STATE_yield['geoid'].unique()
state_yield_df = state_yield_df[state_yield_df['geoid'].isin(valid_geoids)].copy()
state_yield_df.sort_values(['geoid', 'year'], ascending=[True, True], inplace=True)
state_area_df = state_area_df[state_area_df['geoid'].isin(valid_geoids)].copy()
mask = state_yield_df['model'] != 'AquaCrop'
state_yield_df.loc[mask, 'year'] = state_yield_df.loc[mask, 'year'] + 1979


# now `state_yield_df` has columns:
#   year, geoid, state, model, experiment, yield_t_ha
print(state_yield_df.head())




## Plot Taylor Diragram
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl
import skill_metrics as sm

def compute_anomalies(arr):
    n = len(arr)
    ma = np.zeros(n)
    for i in range(n):
        s = max(0, i-2)
        e = min(n-1, i+2)
        ma[i] = np.nanmean(arr[s:e+1])
    return ma, arr - ma

# 2) detrend by subtracting 5‑yr moving average, then add back state mean
def detrend_preserve_mean_mavg(df,
                               group_cols=['geoid','model','experiment'],
                               time_col='year',
                               val_col='yield_t_ha',
                               out_col='yield_dt'):
    df2 = df.copy()
    df2[out_col] = np.nan
    
    # iterate groups
    for keys, sub in df2.groupby(group_cols, sort=False):
        # make sure it's sorted in time
        sub = sub.sort_values(time_col)
        
        arr = sub[val_col].values
        _, anom = compute_anomalies(arr)
        
        # write back into the right rows
        df2.loc[sub.index, out_col] = anom + arr.mean()
    
    return df2


def compute_weighted_stats(df_mod, df_obs, state_area_df, yield_col='yield_dt'):
    df_m = df_mod.merge(state_area_df[['geoid','total_growing_area']], on='geoid')
    df_o = df_obs.merge(state_area_df[['geoid','total_growing_area']], on='geoid')
    df_o['production'] = df_o[yield_col] * df_o['total_growing_area']
    w_state = df_o.groupby('geoid')['production'].sum()
    w_state = w_state / w_state.sum()
    T = df_m['year'].nunique()
    df_m['w'] = df_m['geoid'].map(w_state) / T
    df_o['w'] = df_o['geoid'].map(w_state) / T
    mu_m = (df_m['w'] * df_m[yield_col]).sum()
    mu_o = (df_o['w'] * df_o[yield_col]).sum()
    var_m = (df_m['w'] * (df_m[yield_col]-mu_m)**2).sum()
    var_o = (df_o['w'] * (df_o[yield_col]-mu_o)**2).sum()
    sigma_m = np.sqrt(var_m)
    sigma_o = np.sqrt(var_o)
    cov = (df_m['w'] * (df_m[yield_col]-mu_m)*(df_o[yield_col]-mu_o)).sum()
    r = cov / (sigma_m * sigma_o)
    delta2 = (df_m['w'] * (((df_m[yield_col]-mu_m)-(df_o[yield_col]-mu_o))**2)).sum()
    rmse = np.sqrt((df_m['w'] * (df_m[yield_col] - df_o[yield_col])**2).sum())
    return sigma_m, r, np.sqrt(delta2), rmse

# 4) Apply detrending
state_yield_dt = detrend_preserve_mean_mavg(state_yield_df)
USDA_STATE_yield_dt = detrend_preserve_mean_mavg(
    USDA_STATE_yield,
    group_cols=['geoid'],    # only group by state
    time_col='year',
    val_col='yield_t_ha',
    out_col='yield_dt'
)



# 1) Apply detrending (ensure USDA only groups by 'geoid')
state_yield_dt = detrend_preserve_mean_mavg(
    state_yield_df,
    group_cols=['geoid','model','experiment'],
    time_col='year',
    val_col='yield_t_ha',
    out_col='yield_dt'
)
USDA_STATE_yield_dt = detrend_preserve_mean_mavg(
    USDA_STATE_yield,
    group_cols=['geoid'],
    time_col='year',
    val_col='yield_t_ha',
    out_col='yield_dt'
)

# 2) Experiments, markers, models, and color map
experiments = ['default', 'harmnon', 'fullharm']
exp_markers = {'default':'D', 'harmnon':'^', 'fullharm':'v'}
GGCMI_models = [
    'CGMS-WOFOST','CLM-Crop','EPIC-Boku','EPIC-IIASA','EPIC-TAMU',
    'GEPIC','LPJ-GUESS','LPJmL','ORCHIDEE-crop','PEGASUS',
    'pDSSAT','PEPIC','pAPSIM', 'PRYSBI2']
models = ['FAO','AquaCrop'] + GGCMI_models
cmap = plt.get_cmap('tab20', len(models))
color_map = {m: mpl.colors.to_hex(cmap(i/len(models))) for i,m in enumerate(models)}
color_map.update({'FAO':'blue','AquaCrop':'red','EPIC-IIASA':'peachpuff'})
tickCOR = np.concatenate((np.arange(0,1.0,0.2), [0.9,0.95,0.99,1.0]))

# 3) Compute reference (absolute) and set up normalization
sigma_ref_abs, _, _, _ = compute_weighted_stats(
    USDA_STATE_yield_dt,
    USDA_STATE_yield_dt,
    state_area_df,
    yield_col='yield_dt'
)
# normalized reference is 1
sigma_ref_norm = 1.0

# 4) Set up figure & draw normalized Taylor grid
fig, ax = plt.subplots(figsize=(12,8), constrained_layout=True)
plt.rcParams.update({'font.size':12,'font.family':'sans-serif'})
sm.taylor_diagram(
    np.array([sigma_ref_norm]),  # reference σ = 1
    np.array([0.0]),            # reference CRMSD = 0
    np.array([1.0]),            # reference correlation = 1
    markerLegend='off',
    styleOBS='-',
    colOBS='k',
    markerOBS='*',
    titleOBS='USDA',
    tickCOR=tickCOR,
    axisMax=3,                  # up to 3 × σ_ref
    numberPanels=1
)
statistics_sum = []

# 5) Plot each model/experiment as normalized points
for exp in experiments:
    for model in models:
        dfm = state_yield_dt[
            (state_yield_dt['model'] == model) &
            (state_yield_dt['experiment'] == exp)
        ]
        if dfm.empty:
            continue

        # get absolute metrics
        sigma_m_abs, r, crmsd_abs, _ = compute_weighted_stats(
            dfm,
            USDA_STATE_yield_dt,
            state_area_df,
            yield_col='yield_dt'
        )

        # normalize by the reference
        sigma_m = sigma_m_abs / sigma_ref_abs
        crmsd  = crmsd_abs  / sigma_ref_abs
        r = np.clip(r, -1.0, 1.0)
        statistics_sum.append({
            'model': model,
            'experiment': exp,
            'nstd': sigma_m,
            'r': r,
            'nrmsd': crmsd
        })
        # convert to Cartesian coords on normalized plot
        x = sigma_m * r
        y = sigma_m * np.sqrt(max(0.0, 1.0 - r**2))

        edge = 'k' if model == 'AquaCrop' else 'none'
        ew   = 1.2 if model == 'AquaCrop' else 0.0
        
        ax.plot(
            x, y,
            marker=exp_markers[exp],
            linestyle='None',
            markersize=8,
            markerfacecolor=color_map[model],
            markeredgecolor=edge,        # outline only for AquaCrop
            markeredgewidth=ew,          # thicker edge only for AquaCrop
            alpha=0.8
        )

# 6) Legends and title
from matplotlib.lines import Line2D
model_handles = [
    Line2D([0],[0], marker='o', color='w', markerfacecolor=color_map[m], markeredgecolor=color_map[m], markersize=6, label=m)
    for m in models[1:]
]
exp_handles = [
    Line2D([0],[0], marker=exp_markers[e], color='k', linestyle='None', markersize=6, label=e)
    for e in experiments
]
leg1 = fig.legend(handles=model_handles, loc='lower right', bbox_to_anchor=(1.01,0.3), frameon=False)
leg2 = fig.legend(handles=exp_handles,   loc='lower right', bbox_to_anchor=(0.965,0.15), frameon=False)
ax.add_artist(leg1)
plt.savefig('Taylor_diagram.png',  bbox_inches='tight',dpi=600)
plt.savefig('Taylor_diagram.pdf',  bbox_inches='tight',dpi=600)

plt.show()


## Plot temporal taylor diagram

state_yield_dt['yield_temp'] = (
    state_yield_dt
      .groupby(['geoid','model','experiment'])['yield_dt']
      .transform(lambda x: x - x.mean())
)
USDA_STATE_yield_dt['yield_temp'] = (
    USDA_STATE_yield_dt
      .groupby('geoid')['yield_dt']
      .transform(lambda x: x - x.mean())
)
sigma_ref_t, _, _, _ = compute_weighted_stats(
    USDA_STATE_yield_dt, USDA_STATE_yield_dt, state_area_df, yield_col='yield_temp'
)
fig, ax = plt.subplots(figsize=(12,8), constrained_layout=True)
plt.rcParams.update({'font.size':12,'font.family':'sans-serif'})
sm.taylor_diagram(
    np.array([sigma_ref_norm]),  # reference σ = 1
    np.array([0.0]),            # reference CRMSD = 0
    np.array([1.0]),            # reference correlation = 1
    markerLegend='off',
    styleOBS='-',
    colOBS='k',
    markerOBS='*',
    titleOBS='USDA',
    tickCOR=tickCOR,
    axisMax=3,                  # up to 3 × σ_ref
    numberPanels=2
)


for exp in experiments:
    for model in models:
        # select the zero‑mean series
        dfm = state_yield_dt[
            (state_yield_dt['model']==model) &
            (state_yield_dt['experiment']==exp)
        ]
        if dfm.empty:
            continue

        # reference obs are also zero‑mean
        obs = USDA_STATE_yield_dt.copy()

        # get metrics on the 'yield_temp' column
        sigma_m_abs, r, crmsd_abs, _ = compute_weighted_stats(
            dfm,
            obs,
            state_area_df,
            yield_col='yield_temp'
        )
        sigma_m = sigma_m_abs / sigma_ref_t
        crmsd  = crmsd_abs  / sigma_ref_t
        r = np.clip(r, -1.0, 1.0)

        x = sigma_m * r
        y = sigma_m * np.sqrt(max(0.0, 1.0 - r**2))

        edge = 'k' if model == 'AquaCrop' else 'none'
        ew   = 1.2 if model == 'AquaCrop' else 0.0        
        ax.plot(
            x, y,
            marker=exp_markers[exp],
            linestyle='None',
            markersize=8,
            markerfacecolor=color_map[model],
            markeredgecolor=edge,        # outline only for AquaCrop
            markeredgewidth=ew,          # thicker edge only for AquaCrop
            alpha=0.8
        )
from matplotlib.lines import Line2D
model_handles = [
    Line2D([0],[0], marker='o', color='w', markerfacecolor=color_map[m], markeredgecolor=color_map[m], markersize=6, label=m)
    for m in models[1:]
]
exp_handles = [
    Line2D([0],[0], marker=exp_markers[e], color='k', linestyle='None', markersize=6, label=e)
    for e in experiments
]
leg1 = fig.legend(handles=model_handles, loc='lower right', bbox_to_anchor=(1.2,0.3), frameon=False)
leg2 = fig.legend(handles=exp_handles,   loc='lower right', bbox_to_anchor=(1.15,0.15), frameon=False)
ax.add_artist(leg1)
fig.canvas.draw()

plt.savefig('Taylor_diagram_temporal.png',  bbox_inches='tight',dpi=600)
plt.savefig('Taylor_diagram_temporal.pdf',  bbox_inches='tight',dpi=600)

plt.show()


## Plot spatial Taylor diagram

spatial_mod = (
    state_yield_dt
      .groupby(['geoid','model','experiment'], as_index=False)['yield_t_ha']
      .mean()
)
spatial_mod['year'] = 1

spatial_obs = (
    USDA_STATE_yield_dt
      .groupby('geoid', as_index=False)['yield_t_ha']
      .mean()
)
spatial_obs['year'] = 1
sigma_ref_s, _, _, _ = compute_weighted_stats(
    spatial_obs, spatial_obs, state_area_df, yield_col='yield_t_ha'
)
fig, ax = plt.subplots(figsize=(12,8), constrained_layout=True)
plt.rcParams.update({'font.size':12,'font.family':'sans-serif'})
sm.taylor_diagram(
    np.array([sigma_ref_norm]),  # reference σ = 1
    np.array([0.0]),            # reference CRMSD = 0
    np.array([1.0]),            # reference correlation = 1
    markerLegend='off',
    styleOBS='-',
    colOBS='k',
    markerOBS='*',
    titleOBS='USDA',
    tickCOR=tickCOR,
    axisMax=3,                  # up to 3 × σ_ref
    numberPanels=1
)

for exp in experiments:
    for model in models:
        dfm_s = spatial_mod[
            (spatial_mod['model']==model) &
            (spatial_mod['experiment']==exp)
        ]
        if dfm_s.empty:
            continue

        sigma_m_abs, r, crmsd_abs, _ = compute_weighted_stats(
            dfm_s,
            spatial_obs,
            state_area_df,
            yield_col='yield_t_ha'
        )
        sigma_m = sigma_m_abs / sigma_ref_s
        crmsd  = crmsd_abs  / sigma_ref_s
        r = np.clip(r, -1.0, 1.0)

        x = sigma_m * r
        y = sigma_m * np.sqrt(max(0.0, 1.0 - r**2))

        edge = 'k' if model == 'AquaCrop' else 'none'
        ew   = 1.2 if model == 'AquaCrop' else 0.0        
        ax.plot(
            x, y,
            marker=exp_markers[exp],
            linestyle='None',
            markersize=8,
            markerfacecolor=color_map[model],
            markeredgecolor=edge,        # outline only for AquaCrop
            markeredgewidth=ew,          # thicker edge only for AquaCrop
            alpha=0.8
        )
from matplotlib.lines import Line2D
model_handles = [
    Line2D([0],[0], marker='o', color='w', markerfacecolor=color_map[m], markeredgecolor=color_map[m], markersize=6, label=m)
    for m in models[1:]
]
exp_handles = [
    Line2D([0],[0], marker=exp_markers[e], color='k', linestyle='None', markersize=6, label=e)
    for e in experiments
]
leg1 = fig.legend(handles=model_handles, loc='lower right', bbox_to_anchor=(1.01,0.3), frameon=False)
leg2 = fig.legend(handles=exp_handles,   loc='lower right', bbox_to_anchor=(0.965,0.15), frameon=False)
ax.add_artist(leg1)
plt.savefig('Taylor_diagram_spatial.png',  bbox_inches='tight',dpi=600)
plt.savefig('Taylor_diagram_spatial.pdf',  bbox_inches='tight',dpi=600)
plt.show()


## Plot state-level evaluation map
experiment_to_plot = 'fullharm'
sim = state_yield_df[state_yield_df['experiment']==experiment_to_plot]
import pandas as pd
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
from scipy.stats import pearsonr
import matplotlib as mpl

# — assume these are already loaded in memory —
# state_yield_df: columns = year, geoid, model, experiment, yield_t_ha
# USDA_STATE_yield: columns = geoid, year, yield_t_ha

# 1. Filter to the 'fullharm' experiment
experiment_to_plot = 'fullharm'
sim = state_yield_df[state_yield_df['experiment']==experiment_to_plot]

# 2. Compute metrics per state & model
records = []
for model in sim['model'].unique():
    print(model)
    dfm = sim[sim['model']==model]
    # merge with obs, automatically renaming the yield columns
    df = dfm.merge(
        USDA_STATE_yield,
        on=['geoid','year'],
        how='inner',
        suffixes=('_sim','_obs')
    )
    for geoid, grp in df.groupby('geoid'):
        s = grp['yield_t_ha_sim']
        o = grp['yield_t_ha_obs']
        μs, μo = s.mean(), o.mean()
        σs, σo = s.std(ddof=0), o.std(ddof=0)
        bias_pct = 100 * (μs - μo) / μo
        sd_diff  = 100 * (σs - σo) / σo
        corr     = pearsonr(s, o)[0] if len(grp) >= 2 else np.nan
        rmse     = np.sqrt(np.mean((s - o)**2))
        nrmse    = rmse / σo
        records.append({
            'model':    model,
            'geoid':    geoid,
            'bias_pct': bias_pct,
            'sd_diff':  sd_diff,
            'corr':     corr,
            'nrmse':    nrmse
        })

metrics_df = pd.DataFrame.from_records(records)

# 3. Load U.S. state shapefile (make sure it has a GEOID-like column)
states_gdf = gdf
states_gdf = states_gdf.rename(columns={'GEOID':'geoid'})

# 4. Plot specs for each metric
plot_specs = {
    'bias_pct': ('Bias %',     (-100,100),   'RdBu'),
    'sd_diff':  ('SD difference %', (-100,100),     'RdBu'),
    'corr':     ('Correlation',  (-1,1),     'RdBu'),
    'nrmse':    ('NRMSE',        (0,10),      'Reds')
}

# 5. Loop through metrics and make a 2×7 panel map
for mkey, (title, vlim, cmap) in plot_specs.items():
    models = sorted(metrics_df['model'].unique())
    n = len(models)
    cols = 4
    rows = int(np.ceil(n/cols))
    fig, axes = plt.subplots(rows, cols, figsize=(6*cols, 4*rows),
                             subplot_kw={'xticks':[], 'yticks':[]})
    axes = axes.flatten()

    for ax, model in zip(axes, models):
        gdf_df = states_gdf.merge(
            metrics_df[metrics_df['model']==model][['geoid', mkey]],
            on='geoid', how='left'
        )
        gdf_df.plot(column=mkey, ax=ax,
                 vmin=vlim[0], vmax=vlim[1],
                 cmap=cmap, edgecolor = 'black', linewidth = 0.7,
                 missing_kwds={'color':'darkgrey'})
        ax.set_title(model, fontsize= 25 )

    # hide any unused subplots
    for ax in axes[n:]:
        ax.axis('off')

    # add a single colorbar
    sm = mpl.cm.ScalarMappable(
        cmap=cmap,
        norm=mpl.colors.Normalize(vmin=vlim[0], vmax=vlim[1])
    )
    sm._A = []
    cax = fig.add_axes([0.3, -0.03, 0.4, 0.05])
    cbar = fig.colorbar(sm, cax=cax, orientation='horizontal')
    cbar.set_label(title, fontsize = 25)
    cbar.ax.tick_params(labelsize=25) 
    fig.tight_layout()
    f'{experiment_to_plot}_{mkey}_state_map.png'
    plt.savefig(f'{experiment_to_plot}_{mkey}_state_map.png',  bbox_inches='tight',dpi=600)
    plt.savefig(f'{experiment_to_plot}_{mkey}_state_map.pdf',  bbox_inches='tight',dpi=600)
    plt.show()

experiment_to_plot = 'harmnon'
sim = state_yield_df[state_yield_df['experiment']==experiment_to_plot]

# — assume these are already loaded in memory —
# state_yield_df: columns = year, geoid, model, experiment, yield_t_ha
# USDA_STATE_yield: columns = geoid, year, yield_t_ha

# 1. Filter to the 'fullharm' experiment
experiment_to_plot = 'fullharm'
sim = state_yield_df[state_yield_df['experiment']==experiment_to_plot]

# 2. Compute metrics per state & model
records = []
for model in sim['model'].unique():
    print(model)
    dfm = sim[sim['model']==model]
    # merge with obs, automatically renaming the yield columns
    df = dfm.merge(
        USDA_STATE_yield,
        on=['geoid','year'],
        how='inner',
        suffixes=('_sim','_obs')
    )
    for geoid, grp in df.groupby('geoid'):
        s = grp['yield_t_ha_sim']
        o = grp['yield_t_ha_obs']
        μs, μo = s.mean(), o.mean()
        σs, σo = s.std(ddof=0), o.std(ddof=0)
        bias_pct = 100 * (μs - μo) / μo
        sd_diff  = 100 * (σs - σo) / σo
        corr     = pearsonr(s, o)[0] if len(grp) >= 2 else np.nan
        rmse     = np.sqrt(np.mean((s - o)**2))
        nrmse    = rmse / σo
        records.append({
            'model':    model,
            'geoid':    geoid,
            'bias_pct': bias_pct,
            'sd_diff':  sd_diff,
            'corr':     corr,
            'nrmse':    nrmse
        })

metrics_df = pd.DataFrame.from_records(records)

# 3. Load U.S. state shapefile (make sure it has a GEOID-like column)
states_gdf = gdf
states_gdf = states_gdf.rename(columns={'GEOID':'geoid'})

# 4. Plot specs for each metric
plot_specs = {
    'bias_pct': ('Bias %',     (-100,100),   'RdBu'),
    'sd_diff':  ('SD difference %', (-100,100),     'RdBu'),
    'corr':     ('Correlation',  (-1,1),     'RdBu'),
    'nrmse':    ('NRMSE',        (0,10),      'Reds')
}

# 5. Loop through metrics and make a 2×7 panel map
for mkey, (title, vlim, cmap) in plot_specs.items():
    models = sorted(metrics_df['model'].unique())
    n = len(models)
    cols = 4
    rows = int(np.ceil(n/cols))
    fig, axes = plt.subplots(rows, cols, figsize=(6*cols, 4*rows),
                             subplot_kw={'xticks':[], 'yticks':[]})
    axes = axes.flatten()

    for ax, model in zip(axes, models):
        gdf_df = states_gdf.merge(
            metrics_df[metrics_df['model']==model][['geoid', mkey]],
            on='geoid', how='left'
        )
        gdf_df.plot(column=mkey, ax=ax,
                 vmin=vlim[0], vmax=vlim[1],
                 cmap=cmap, edgecolor = 'black', linewidth = 0.7,
                 missing_kwds={'color':'darkgrey'})
        ax.set_title(model, fontsize= 25 )

    # hide any unused subplots
    for ax in axes[n:]:
        ax.axis('off')

    # add a single colorbar
    sm = mpl.cm.ScalarMappable(
        cmap=cmap,
        norm=mpl.colors.Normalize(vmin=vlim[0], vmax=vlim[1])
    )
    sm._A = []
    cax = fig.add_axes([0.3, -0.03, 0.4, 0.05])
    cbar = fig.colorbar(sm, cax=cax, orientation='horizontal')
    cbar.set_label(title, fontsize = 25)
    cbar.ax.tick_params(labelsize=25) 
    fig.tight_layout()
    f'{experiment_to_plot}_{mkey}_state_map.png'
    plt.savefig(f'{experiment_to_plot}_{mkey}_state_map.png',  bbox_inches='tight',dpi=600)
    plt.savefig(f'{experiment_to_plot}_{mkey}_state_map.pdf',  bbox_inches='tight',dpi=600)
    plt.show()
