"""Soil-profile setup before the AquaCrop year loop."""

import numpy as np
import pandas as pd

try:
    from soiltexture import getTexture
except ModuleNotFoundError:
    getTexture = None

from aquacrop_pipeline.inputs import AquaCropInputPaths
from aquacrop_pipeline.inputs import load_soil_hydraulic_properties
from aquacrop_pipeline.inputs import load_soil_rew_cn


SOIL_PROFILE_DEPTH_BOUNDS = [(0, 0.05), (0.05, 0.15), (0.15, 0.3), (0.3, 0.6), (0.6, 1), (1, 2)]


def classify_usda_texture(sand_perc, clay_perc):
    """Fallback USDA texture classifier used when soiltexture is unavailable."""
    sand = float(sand_perc)
    clay = float(clay_perc)
    silt = 100 - sand - clay

    if (silt + 1.5 * clay) < 15:
        return "sand"
    if (silt + 1.5 * clay) >= 15 and (silt + 2 * clay) < 30:
        return "loamy sand"
    if (
        (clay >= 7 and clay < 20 and sand > 52 and (silt + 2 * clay) >= 30)
        or (clay < 7 and silt < 50 and (silt + 2 * clay) >= 30)
    ):
        return "sandy loam"
    if clay >= 7 and clay < 27 and silt >= 28 and silt < 50 and sand <= 52:
        return "loam"
    if (silt >= 50 and clay >= 12 and clay < 27) or (silt >= 50 and silt < 80 and clay < 12):
        return "silt loam"
    if silt >= 80 and clay < 12:
        return "silt"
    if clay >= 20 and clay < 35 and silt < 28 and sand > 45:
        return "sandy clay loam"
    if clay >= 27 and clay < 40 and sand > 20 and sand <= 45:
        return "clay loam"
    if clay >= 27 and clay < 40 and sand <= 20:
        return "silty clay loam"
    if clay >= 35 and sand > 45:
        return "sandy clay"
    if clay >= 40 and silt >= 40:
        return "silty clay"
    return "clay"


def identify_soil_texture_class(sand_perc, clay_perc):
    """Return the AquaCrop soil texture class name for USDA sand/clay percentages."""
    soil_texture_data = pd.DataFrame(
        {
            "texture_class_original": [
                "sand",
                "loamy sand",
                "sandy loam",
                "loam",
                "silt loam",
                "silt",
                "sandy clay loam",
                "clay loam",
                "silty clay loam",
                "sandy clay",
                "silty clay",
                "clay",
            ],
            "texture_class_original_AquaCrop": [
                "Sand",
                "LoamySand",
                "SandyLoam",
                "Loam",
                "SiltLoam",
                "Silt",
                "SandyClayLoam",
                "ClayLoam",
                "SiltClayLoam",
                "SandyClay",
                "SiltyClay",
                "Clay",
            ],
        }
    )
    if getTexture is None:
        texture = classify_usda_texture(sand_perc, clay_perc)
    else:
        texture = getTexture(sand_perc, clay_perc, classification="USDA")
    return soil_texture_data[
        soil_texture_data["texture_class_original"] == texture
    ]["texture_class_original_AquaCrop"].values[0]


def load_hydraulic_properties(soil_texture, input_paths: AquaCropInputPaths, sol_cache=None):
    """Load and cache SOL hydraulic properties in the original main-script shape."""
    file_path = str(input_paths.aquacrop_data_subdir / f"{soil_texture}.SOL")
    if sol_cache is not None and file_path in sol_cache:
        return sol_cache[file_path]

    soil_properties = load_soil_hydraulic_properties(input_paths, soil_texture)
    props = {
        "th_WP": soil_properties.th_wp,
        "th_FC": soil_properties.th_fc,
        "th_SAT": soil_properties.th_sat,
        "REW": soil_properties.rew,
        "Ksat": soil_properties.ksat,
        "Penebility": soil_properties.penetrability,
    }
    if sol_cache is not None:
        sol_cache[file_path] = props
    return props


def assign_soil_hydraulic_properties(
    gsde_sand,
    gsde_clay,
    gsde_silt,
    gsde_depth_bounds,
    zmid_list,
    input_paths: AquaCropInputPaths,
    sol_cache=None,
):
    """Assign AquaCrop hydraulic properties to soil compartments."""
    num_layers = len(gsde_sand)
    texture_to_props = {}
    layer_textures = []

    for i in range(num_layers):
        sand = gsde_sand[i]
        clay = gsde_clay[i]
        silt = gsde_silt[i]

        nan_count = np.isnan(sand) + np.isnan(clay) + np.isnan(silt)
        if nan_count == 1:
            if np.isnan(sand):
                sand = 100 - (clay + silt)
            elif np.isnan(clay):
                clay = 100 - (sand + silt)
            elif np.isnan(silt):
                silt = 100 - (sand + clay)

        total = sand + clay + silt
        if total == 0:
            raise ValueError(f"At GSDE layer {i}, the sum of sand, clay, and silt is zero.")
        norm_sand = (sand / total) * 100
        norm_clay = (clay / total) * 100
        texture = identify_soil_texture_class(norm_sand, norm_clay)
        layer_textures.append(texture)
        if texture not in texture_to_props:
            texture_to_props[texture] = load_hydraulic_properties(texture, input_paths, sol_cache)

    th_wp_list = []
    th_fc_list = []
    th_sat_list = []
    rew_list = []
    ksat_list = []
    penebility_list = []
    layer_list = []
    texture_list = []
    current_layer = 0

    for idx, zmid in enumerate(zmid_list):
        assigned_layer = None
        for layer_idx, (zmin, zmax) in enumerate(gsde_depth_bounds):
            if zmid >= zmin and zmid < zmax:
                assigned_layer = layer_idx
                break
        if assigned_layer is None:
            assigned_layer = num_layers - 1

        comp_texture = layer_textures[assigned_layer]
        props = texture_to_props[comp_texture]

        th_wp_arr = np.atleast_1d(props["th_WP"])
        th_fc_arr = np.atleast_1d(props["th_FC"])
        th_sat_arr = np.atleast_1d(props["th_SAT"])
        ksat_arr = np.atleast_1d(props["Ksat"])
        penebility_arr = np.atleast_1d(props["Penebility"])

        th_wp_val = th_wp_arr[assigned_layer] if th_wp_arr.size > assigned_layer else th_wp_arr[-1]
        th_fc_val = th_fc_arr[assigned_layer] if th_fc_arr.size > assigned_layer else th_fc_arr[-1]
        th_sat_val = th_sat_arr[assigned_layer] if th_sat_arr.size > assigned_layer else th_sat_arr[-1]
        ksat_val = ksat_arr[assigned_layer] if ksat_arr.size > assigned_layer else ksat_arr[-1]
        penebility_val = (
            penebility_arr[assigned_layer] if penebility_arr.size > assigned_layer else penebility_arr[-1]
        )
        rew_val = props["REW"]

        th_wp_list.append(th_wp_val)
        th_fc_list.append(th_fc_val)
        th_sat_list.append(th_sat_val)
        rew_list.append(rew_val)
        ksat_list.append(ksat_val)
        penebility_list.append(penebility_val)
        texture_list.append(comp_texture)

        if idx == 0:
            current_layer = 1
        else:
            prev_zmid = zmid_list.iloc[idx - 1] if hasattr(zmid_list, "iloc") else zmid_list[idx - 1]
            prev_assigned = None
            for layer_idx, (zmin, zmax) in enumerate(gsde_depth_bounds):
                if prev_zmid >= zmin and prev_zmid < zmax:
                    prev_assigned = layer_idx
                    break
            if prev_assigned is None or layer_textures[prev_assigned] != layer_textures[assigned_layer]:
                current_layer += 1
        layer_list.append(current_layer)

    return (
        th_wp_list,
        th_fc_list,
        th_sat_list,
        rew_list,
        ksat_list,
        penebility_list,
        layer_list,
        texture_list,
    )


def adjust_size_compartments(dz, RootMax):
    """Adjust AquaCrop soil compartment sizes."""
    tot_depth_c = sum(dz)
    nr_comp = len(dz)
    if nr_comp < 12:
        nr_comp = nr_comp + 1
        if (RootMax - tot_depth_c) > 0.1:
            dz.append(0.1)
        else:
            dz.append(RootMax - tot_depth_c)
        tot_depth_c = tot_depth_c + dz[nr_comp - 1]
        while nr_comp < 12 and (tot_depth_c + 0.00001) < RootMax:
            nr_comp = nr_comp + 1
            if (RootMax - tot_depth_c) > 0.1:
                dz.append(0.1)
            else:
                dz.append(RootMax - tot_depth_c)
            tot_depth_c = tot_depth_c + dz[nr_comp - 1]
    if (tot_depth_c + 0.00001) < RootMax:
        for i in range(12):
            f_add = (RootMax / 0.1 - 12) / 78
            dz[i] = 0.1 * (1 + (i + 1) * f_add)
            dz[i] = 0.05 * np.round(dz[i] * 20)
        tot_depth_c = 0
        for i in range(12):
            tot_depth_c = tot_depth_c + dz[i]
        if tot_depth_c < RootMax:
            while tot_depth_c < RootMax:
                dz[11] = dz[11] + 0.05
                tot_depth_c = tot_depth_c + 0.05
        else:
            while (tot_depth_c - 0.04999999) >= RootMax:
                dz[11] = dz[11] - 0.05
                tot_depth_c = tot_depth_c - 0.05
    return dz


def determine_parameter_cr(z_profile):
    """Calculate AquaCrop capillary-rise parameters for each compartment."""
    Soil_CRa = np.zeros((len(z_profile.dz)))
    Soil_CRb = np.zeros((len(z_profile.dz)))
    for i in range(len(z_profile.dz)):
        ksat = z_profile.Ksat[i]
        a_cr_sandy = -0.3112 - ksat / 100000
        b_cr_sandy = -1.4936 + 0.2416 * np.log(ksat)
        a_cr_loamy = -0.4986 + 9 * ksat / 100000
        b_cr_loamy = -2.1320 + 0.4778 * np.log(ksat)
        a_cr_sandy_clayey = -0.5677 - 4 * ksat / 100000
        b_cr_sandy_clayey = -3.7189 + 0.5922 * np.log(ksat)
        a_cr_silty_clayey = -0.6366 + 8 * ksat / 10000
        b_cr_silty_clayey = -1.9165 + 0.7063 * np.log(ksat)
        if z_profile.th_SAT[i] <= 0.55:
            if z_profile.th_WP[i] >= 0.2:
                if z_profile.th_SAT[i] >= 0.49 and z_profile.th_FC[i] >= 0.4:
                    a_cr = a_cr_silty_clayey
                    b_cr = b_cr_silty_clayey
                else:
                    a_cr = a_cr_sandy_clayey
                    b_cr = b_cr_sandy_clayey
            else:
                if z_profile.th_FC[i] < 0.23:
                    a_cr = a_cr_sandy
                    b_cr = b_cr_sandy
                else:
                    if z_profile.th_WP[i] > 0.16 and ksat < 100:
                        a_cr = a_cr_sandy_clayey
                        b_cr = b_cr_sandy_clayey
                    else:
                        if z_profile.th_WP[i] < 0.06 and z_profile.th_FC[i] < 0.28 and ksat > 750:
                            a_cr = a_cr_sandy
                            b_cr = b_cr_sandy
                        else:
                            a_cr = a_cr_loamy
                            b_cr = b_cr_loamy
        else:
            a_cr = a_cr_silty_clayey
            b_cr = b_cr_silty_clayey
        Soil_CRa[i] = a_cr
        Soil_CRb[i] = b_cr
    return Soil_CRa, Soil_CRb


def calculate_sx_top_bottom(SmaxTopQuarter, SmaxBotQuarter):
    """Calculate SxTop and SxBot from AquaCrop root extraction parameters."""
    v1 = SmaxTopQuarter
    v2 = SmaxBotQuarter
    if np.abs(v1 - v2) < 1e-12:
        return v1, v2
    if SmaxTopQuarter < SmaxBotQuarter:
        v1 = SmaxBotQuarter
        v2 = SmaxTopQuarter
    x = 3 * v2 / (v1 - v2)
    if x < 0.5:
        v11 = (4 / 3.5) * v1
        v22 = 0
    else:
        v11 = (x + 3.5) * v1 / (x + 3)
        v22 = (x - 0.5) * v2 / x
    if SmaxTopQuarter > SmaxBotQuarter:
        return v11, v22
    return v22, v11


def prepare_soil_profile(
    *,
    sand_perc,
    clay_perc,
    silt_perc,
    soil_depth_bounds=None,
    RootMax,
    SmaxBotQuarter,
    crop_para,
    input_paths: AquaCropInputPaths,
    sol_cache=None,
    dz_num=12,
):
    """Prepare AquaCrop soil profile and static soil hydraulic parameters."""
    if soil_depth_bounds is None:
        if len(sand_perc) > len(SOIL_PROFILE_DEPTH_BOUNDS):
            raise ValueError("soil_depth_bounds is required when more than six soil layers are provided")
        depth_bounds = SOIL_PROFILE_DEPTH_BOUNDS[: len(sand_perc)]
    else:
        depth_bounds = list(soil_depth_bounds)
        if len(depth_bounds) != len(sand_perc):
            raise ValueError("soil_depth_bounds must have the same length as sand_perc/clay_perc/silt_perc")

    dz = [0.1] * 12
    dz = adjust_size_compartments(dz, RootMax)
    z_profile = pd.DataFrame(np.empty((len(dz), 4)), columns=["Comp", "Layer", "dz", "dzsum"])

    z_profile.dz = dz
    z_profile.dzsum = np.cumsum(z_profile.dz)
    z_profile.Comp = np.arange(len(dz))
    z_profile.Layer = np.nan
    z_profile["zBot"] = z_profile.dzsum
    z_profile["z_top"] = z_profile["zBot"] - z_profile.dz
    z_profile["zMid"] = (z_profile["z_top"] + z_profile["zBot"]) / 2

    (
        th_wp_list,
        th_fc_list,
        th_sat_list,
        rew_list,
        ksat_list,
        penebility_list,
        layer_list,
        texture_list,
    ) = assign_soil_hydraulic_properties(
        sand_perc,
        clay_perc,
        silt_perc,
        depth_bounds,
        z_profile["zMid"],
        input_paths,
        sol_cache,
    )
    Compartment_WaterContent = np.zeros(dz_num)
    Compartment_WaterContent[:] = np.array(th_fc_list)
    rew, cn = load_soil_rew_cn(input_paths, str(texture_list[0]))
    z_profile["Pene"] = penebility_list
    z_profile["th_SAT"] = th_sat_list
    z_profile["th_FC"] = th_fc_list
    z_profile["th_WP"] = th_wp_list
    z_profile["th_dry"] = list(np.array(z_profile.th_WP) / 2)
    z_profile["Ksat"] = ksat_list
    z_profile["Layer"] = layer_list
    soil_top_layer = 0.1 if z_profile.dz[0] < 0.1 else z_profile.dz[0]
    soil_n_layer = np.unique(z_profile.Layer).shape[0]
    sx_top, sx_bot = calculate_sx_top_bottom(crop_para[38], SmaxBotQuarter)
    Soil_CRa, Soil_CRb = determine_parameter_cr(z_profile)

    return {
        "Z_profile": z_profile,
        "Compartment_WaterContent": Compartment_WaterContent,
        "REW": rew,
        "CN": cn,
        "Soil_top_layer": soil_top_layer,
        "Soil_nLayer": soil_n_layer,
        "Soil_nComp": len(z_profile.dz),
        "SxTop": sx_top,
        "SxBot": sx_bot,
        "Soil_CRa": Soil_CRa,
        "Soil_CRb": Soil_CRb,
        "th_WP_list": th_wp_list,
        "th_FC_list": th_fc_list,
        "th_SAT_list": th_sat_list,
        "REW_list": rew_list,
        "Ksat_list": ksat_list,
        "Penebility_list": penebility_list,
        "layer_list": layer_list,
        "texture_list": texture_list,
    }
