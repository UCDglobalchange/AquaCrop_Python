"""Static model parameters prepared before the AquaCrop year loop."""

import numpy as np


def _clamp_unit_interval(values):
    clipped = np.array(values, dtype=float)
    for jj in range(len(clipped)):
        if clipped[jj] > 1:
            clipped[jj] = 1
        if clipped[jj] < 0:
            clipped[jj] = 0
    return clipped


def initial_surface_storage(*, field_mngt_bunds, field_mngt_zbund, field_mngt_bund_water):
    """Initialize surface storage from bund settings."""
    if field_mngt_bunds and field_mngt_zbund > 0.001:
        surface_storage = field_mngt_bund_water
        if surface_storage > field_mngt_zbund:
            surface_storage = field_mngt_zbund
    else:
        surface_storage = 0
    return surface_storage


def prepare_static_model_parameters(
    *,
    crop_para,
    plant_pop,
    GDDays_ToEmergence,
    P_up_Expansion,
    P_up_stomata,
    P_up_Senescence,
    P_up_Pollination,
    P_low_Expansion,
    KsShapeFactor_Expansion,
    KsShapeFactor_Stomata,
    KsShapeFactor_Senescence,
):
    """Prepare constants and initial static values used across yearly simulations."""
    field_mngt_bunds = False
    field_mngt_zbund = 0
    field_mngt_bund_water = 0

    P_low_stomata = 1
    P_low_Senescence = 1
    P_low_Pollination = 1
    crop_p_up = _clamp_unit_interval([P_up_Expansion, P_up_stomata, P_up_Senescence, P_up_Pollination])
    crop_p_lo = _clamp_unit_interval([P_low_Expansion, P_low_stomata, P_low_Senescence, P_low_Pollination])

    KsShapeFactor_Pollination = 1
    fshape_w = np.zeros((4))
    fshape_w[0] = KsShapeFactor_Expansion
    fshape_w[1] = KsShapeFactor_Stomata
    fshape_w[2] = KsShapeFactor_Senescence
    fshape_w[3] = KsShapeFactor_Pollination

    RootMin = crop_para[35]
    seed_size = crop_para[41]

    return {
        "GDDMethod": 2,
        "CropType": crop_para[2],
        "Irr_net_cum": 0,
        "FieldMngt_Mulch": False,
        "f_Mulch": 0.5,
        "Pct_Mulch": 50,
        "Wet_surf": 100,
        "MaxIrrSeason": 100000,
        "Irr_cum": 0,
        "Irr_efficiency": 100,
        "NetIrrSMT": 0,
        "Irr_Schedule": [10] * 149,
        "MaxIrr": 100,
        "Protected_Seed": False,
        "Seedling": True if crop_para[3] == 1 else False,
        "Soil_AdjCN": True,
        "Soil_zCN": 0.3,
        "GravelMass_percent": 0,
        "water_table": False,
        "z_WT": 1.5,
        "dz_num": 12,
        "with_beta": True,
        "beta": 12,
        "f_ETadj": 1,
        "plant_Regrowth": False,
        "CC_after_harvest": 0,
        "P_low_stomata": P_low_stomata,
        "P_low_Senescence": P_low_Senescence,
        "P_low_Pollination": P_low_Pollination,
        "crop_p_up": crop_p_up,
        "crop_p_lo": crop_p_lo,
        "KsShapeFactor_Pollination": KsShapeFactor_Pollination,
        "fshape_w": fshape_w,
        "AnaeroPoint": crop_para[18],
        "TimeEarlySenescence": 0,
        "CCx_early_sen": 0,
        "Zr": 0,
        "CCiActual": 0,
        "CC_NoWaterStress": 0,
        "CCx_Adjusted": 0,
        "CCxWithered": 0,
        "CCx_w_ns": 0,
        "Tr_ratio": 1,
        "RootShape": crop_para[37],
        "fshape_root_ws": -6,
        "half_GDDays_ToEmergence": round(GDDays_ToEmergence / 2),
        "RootMin": RootMin,
        "Pct_z_starting": 0.7,
        "Tr_pot": 0,
        "EPot": 0,
        "SizeSeeding": seed_size,
        "CCo": plant_pop * seed_size / 1e8,
        "CD_CGC": crop_para[44],
        "Adjust_soil_CN": False,
        "Management_CNcorrection": 0,
        "CN_adj_YorN": False,
        "FieldMngt_SRinhb": False,
        "FieldMngt_Bunds": field_mngt_bunds,
        "Management_BundHeight": field_mngt_zbund,
        "FieldMngt_BundWater": field_mngt_bund_water,
        "surface_storage": initial_surface_storage(
            field_mngt_bunds=field_mngt_bunds,
            field_mngt_zbund=field_mngt_zbund,
            field_mngt_bund_water=field_mngt_bund_water,
        ),
        "CR_power_x": 16,
        "WC_Germ_Thr": 0.2,
        "KcDecline": crop_para[34],
        "crop_determinacy": crop_para[56],
    }


def determine_water_table_presence(*, water_table, z_profile, z_wt):
    """Determine whether the configured water table intersects the soil profile."""
    if water_table == True:
        idx = z_profile[z_profile.zMid >= z_wt].index
        if idx.shape[0] == 0:
            return False
        return True
    return False
