import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import math
import os
from scipy.signal import detrend
from scipy.stats import spearmanr

Maize_Yield_Calibrated = pd.read_csv(f'County_Maize_Yield_Calibrated.csv', dtype = {'county_FIPS': str})
Maize_Yield_Default = pd.read_csv(f'County_Maize_Yield_Default.csv', dtype = {'county_FIPS': str})
Maize_Yield_Obs = pd.read_csv(f'County_Maize_Yield_USDA.csv', dtype = {'county_FIPS': str})


def calculate_rmse_and_corr(y_true, y_pred):
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    rmse = np.sqrt(np.mean((y_true - y_pred) ** 2))
    corr = np.corrcoef(y_true, y_pred)[0, 1]
    return rmse, corr

def normalized_std(data):
    data = np.array(data)
    mean_val = np.mean(data)
    if mean_val == 0:
        return np.nan
    std_val = np.std(data)
    return std_val / mean_val


All_county_default_rmse_sum = []
All_county_default_rmse_percent_sum = []
All_county_default_cor_sum = []
All_county_default_std_sum = []
All_county_default_bias_sum = []
All_county_default_bias_percent_sum = []
All_county_default_std_ratio_sum = []
All_county_default_nrmse_sum = []



All_county_calibrated_rmse_sum = []
All_county_calibrated_rmse_percent_sum = []
All_county_calibrated_cor_sum = []
All_county_calibrated_std_sum = []
All_county_calibrated_bias_sum = []
All_county_calibrated_bias_percent_sum = []
All_county_calibrated_std_ratio_sum = []
All_county_calibrated_nrmse_sum = []

All_county_obs_std_sum=[]
for county_FIPS in Metadata_ssurgo_simulation_period_All.FIPS_code:
    R_O = Maize_Yield_Obs[Maize_Yield_Obs['county_FIPS']==county_FIPS].obs_yield.values[1:]
    R_D = Maize_Yield_Default[Maize_Yield_Default['county_FIPS']==county_FIPS].total_yield.values[1:]
    R_C = Maize_Yield_Calibrated[Maize_Yield_Calibrated['county_FIPS']==county_FIPS].total_yield.values[1:]
    
    obs_std = normalized_std(R_O)
    All_county_obs_std_sum.append(obs_std)
    
    default_rmse = calculate_rmse_and_corr(R_O,R_D)[0]
    default_rmse_percent = default_rmse / np.mean(R_O)
    default_nrmse = default_rmse / obs_std
    default_cor = calculate_rmse_and_corr(R_O,R_D)[1]
    default_std = normalized_std(R_D)
    default_bias = np.mean(np.array(R_D) - np.array(R_O))
    All_county_default_rmse_sum.append(default_rmse)
    All_county_default_rmse_percent_sum.append(default_rmse_percent*100)
    All_county_default_nrmse_sum.append(default_nrmse)
    All_county_default_cor_sum.append(default_cor)
    All_county_default_std_sum.append(default_std)
    All_county_default_bias_sum.append(default_bias)
    All_county_default_bias_percent_per_year =  np.where(np.array(R_O) != 0, (np.array(R_D) - np.array(R_O))/np.array(R_O), np.nan)
    All_county_default_bias_percent_sum.append(np.nanmean(All_county_default_bias_percent_per_year)*100)
    All_county_default_std_ratio = 100 * (default_std - obs_std) / obs_std   ## Instad of raio, calculate the ralative difference between std
    All_county_default_std_ratio_sum.append(All_county_default_std_ratio)
    
    calibrated_rmse = calculate_rmse_and_corr(R_O,R_C)[0]
    calibrated_rmse_percent = calibrated_rmse / np.mean(R_O)
    calibrated_nrmse = calibrated_rmse / obs_std
    calibrated_cor = calculate_rmse_and_corr(R_O,R_C)[1]
    calibrated_std = normalized_std(R_C)
    calibrated_bias = np.mean(np.array(R_C) - np.array(R_O))
    All_county_calibrated_rmse_sum.append(calibrated_rmse)
    All_county_calibrated_nrmse_sum.append(calibrated_nrmse)
    All_county_calibrated_rmse_percent_sum.append(calibrated_rmse_percent*100)
    All_county_calibrated_cor_sum.append(calibrated_cor)
    All_county_calibrated_std_sum.append(calibrated_std)
    All_county_calibrated_bias_sum.append(calibrated_bias)
    All_county_calibrated_bias_percent_per_year =  np.where(np.array(R_O) != 0, (np.array(R_C) - np.array(R_O))/np.array(R_O), np.nan)
    All_county_calibrated_bias_percent_sum.append(np.nanmean(All_county_calibrated_bias_percent_per_year)*100)
    All_county_calibrated_std_ratio = 100 * (calibrated_std - obs_std) / obs_std ## Instad of raio, calculate the ralative difference between std
    All_county_calibrated_std_ratio_sum.append(All_county_calibrated_std_ratio)



##create df
##loop to calculate bias,rmse


All_county_bias_percent_df = {
    'FIPS_code': Metadata_ssurgo_simulation_period_All.FIPS_code,
    'Default':All_county_default_bias_percent_sum,
    'Calibrated': All_county_calibrated_bias_percent_sum
}

All_county_bias_df = {
    'FIPS_code': Metadata_ssurgo_simulation_period_All.FIPS_code,
    'Default':All_county_default_bias_sum,
    'Calibrated': All_county_calibrated_bias_sum
}


All_county_std_ratio_df = {
    'FIPS_code': Metadata_ssurgo_simulation_period_All.FIPS_code,
    'Default':All_county_default_std_ratio_sum,
    'Calibrated': All_county_calibrated_std_ratio_sum
}

All_county_cor_df = {
    'FIPS_code': Metadata_ssurgo_simulation_period_All.FIPS_code,
    'Default':All_county_default_cor_sum,
    'Calibrated': All_county_calibrated_cor_sum
}

All_county_rmse_df = {
    'FIPS_code': Metadata_ssurgo_simulation_period_All.FIPS_code,
    'Default':All_county_default_rmse_sum,
    'Calibrated': All_county_calibrated_rmse_sum
}

All_county_rmse_percent_df = {
    'FIPS_code': Metadata_ssurgo_simulation_period_All.FIPS_code,
    'Default':All_county_default_rmse_percent_sum,
    'Calibrated': All_county_calibrated_rmse_percent_sum
}

All_county_nrmse_df = {
    'FIPS_code': Metadata_ssurgo_simulation_period_All.FIPS_code,
    'Default':All_county_default_nrmse_sum,
    'Calibrated': All_county_calibrated_nrmse_sum
}



# Create the DataFrame from the dictionary.
All_county_bias_percent_df = pd.DataFrame(All_county_bias_percent_df)
All_county_bias_df = pd.DataFrame(All_county_bias_df)
All_county_nrmse_df = pd.DataFrame(All_county_nrmse_df)
All_county_std_ratio_df = pd.DataFrame(All_county_std_ratio_df)
All_county_cor_df = pd.DataFrame(All_county_cor_df)
All_county_rmse_df = pd.DataFrame(All_county_rmse_df)
All_county_rmse_percent_df = pd.DataFrame(All_county_rmse_percent_df)






import matplotlib.pyplot as plt
import matplotlib.colors as colors
from matplotlib import cm
import geopandas as gpd

# ──────────── 1) Read & preprocess county + state shapefiles ────────────
county_shp_path     = '/group/moniergrp/shqwu/County_Shapefile_2025/tl_2025_us_county.shp'
greatlake_shp_path  = '/group/moniergrp/shqwu/CORN_county/Aquacrop_simulation_data/GreatLakes_shapefile/GL250325_lam.shp'
state_shp_path      = '/group/moniergrp/shqwu/CORN_county/US_state_shapefile/cb_2018_us_state_500k.shp'

gdf_county = gpd.read_file(county_shp_path)
GL_shp     = gpd.read_file(greatlake_shp_path).to_crs(gdf_county.crs)
lake_union = GL_shp.unary_union
# remove lakes
gdf_county['geometry'] = gdf_county.geometry.map(lambda g: g.difference(lake_union))

# drop AK, HI, PR, etc.
exclude_fips     = ['02','15','60','66','69','72','78']
gdf_state        = gpd.read_file(state_shp_path).to_crs(gdf_county.crs)
continental_state= gdf_state[~gdf_state.STATEFP.isin(exclude_fips)]
continental_gdf  = gdf_county[~gdf_county.STATEFP.isin(exclude_fips)]

# ──────────── 2) Merge all your metric DataFrames ────────────
# (you already have: All_county_bias_percent_df, All_county_std_ratio_df, All_county_rmse_percent_df, All_county_cor_df)
merged_bias   = continental_gdf.merge(All_county_bias_percent_df,   left_on='GEOID', right_on='FIPS_code')
merged_sd     = continental_gdf.merge(All_county_std_ratio_df,      left_on='GEOID', right_on='FIPS_code')
merged_rmse   = continental_gdf.merge(All_county_rmse_percent_df,   left_on='GEOID', right_on='FIPS_code')
merged_cor    = continental_gdf.merge(All_county_cor_df,            left_on='GEOID', right_on='FIPS_code')

# ──────────── 3) Set up 4×2 subplot grid ────────────
fig, axes = plt.subplots(4, 2,
                        figsize=(13, 20),
                        constrained_layout=True)

# metrics: (label, merged_df, cmap, vmin, vmax)
rows = [
    ('Bias (%)',                 merged_bias, 'RdBu', -200,  200),
    ('SD difference (%)',        merged_sd,   'RdBu', -300,  300),
    ('Correlation Coefficient',  merged_cor,  'RdBu',   -1,    1),
    ('NRMSE (%)',                merged_rmse, 'Reds',    0,  200)
]

for i, (cbar_label, df, cmap_name, vmin, vmax) in enumerate(rows):
    print(i)
    ax_d, ax_c = axes[i,0], axes[i,1]

    # plot background + state boundaries
    continental_gdf.plot(ax=ax_d, color='grey', edgecolor='black', linewidth=0.1)
    continental_state.boundary.plot(ax=ax_d, edgecolor='black', linewidth=0.4)
    continental_gdf.plot(ax=ax_c, color='grey', edgecolor='black', linewidth=0.1)
    continental_state.boundary.plot(ax=ax_c, edgecolor='black', linewidth=0.4)

    # Default
    df.plot(ax=ax_d,
            column='Default',
            cmap=cmap_name,
            vmin=vmin, vmax=vmax,
            edgecolor='black',
            linewidth=0.1,
            legend=False)
    ax_d.set_axis_off()
    ax_d.text(0.02, 1.05, f'({chr(97 + 2*i)})',
              transform=ax_d.transAxes,
              fontsize=14, fontweight='bold', va='top')

    # Calibrated
    df.plot(ax=ax_c,
            column='Calibrated',
            cmap=cmap_name,
            vmin=vmin, vmax=vmax,
            edgecolor='black',
            linewidth=0.1,
            legend=False)
    ax_c.set_axis_off()
    ax_c.text(0.02, 1.05, f'({chr(98 + 2*i)})',
              transform=ax_c.transAxes,
              fontsize=14, fontweight='bold', va='top')
    if i == 0:
        ax_d.set_title('Field-scale Calibration', fontsize=20, pad=30)
        ax_c.set_title('County-level Calibration',   fontsize=20, pad=30)

    # shared horizontal colorbar for the row
    norm = colors.Normalize(vmin=vmin, vmax=vmax)
    smap = cm.ScalarMappable(norm=norm, cmap=cmap_name)
    smap.set_array([])
    cbar = fig.colorbar(
        smap,
        ax=[ax_d, ax_c],
        orientation='horizontal',
        fraction=0.04,
        shrink=0.8,
        pad=0.02
    )
    ticks = np.linspace(vmin, vmax, 5)
    cbar.set_ticks(ticks)
    cbar.set_label(cbar_label, fontsize=16)
    cbar.ax.tick_params(labelsize=12)
plt.savefig('All_county_evaluation_metrics_mobined.png',bbox_inches='tight', dpi=600)
plt.savefig('All_county_evaluation_metrics_mobined.pdf',bbox_inches='tight', dpi=600)
plt.show()
