"""Daily Step 2: root development."""

import numpy as np

STEP_NUMBER = 2
STEP_NAME = "Root development"
UPDATED_STATE = ("Zr", "S_cor", "root-depth limitation state")


def run(state, context, outputs=None):
    """Run Daily Step 2."""
    values = state.values
    params = context.values

    if values["growing_season"] != True:
        values["Zr"] = 0
        return state

    if values["day"] >= values["planting_date"]:
        values["GDD_now"] = params["GDD"][values["DAP"]]
    zr_pre = np.copy(values["Zr"])

    if values["DAP"] == 0:
        values["Zr"] = params["RootMin"]
        zr_pre = params["RootMin"]
    tadj = values["GDD_now"] - values["Delayed_GDDays"]
    tadj_previous = tadj - params["GDD_daily"][values["DAP"]]
    zini = params["RootMin"] * params["Pct_z_starting"]
    if tadj_previous <= params["half_GDDays_ToEmergence"]:
        zr_pot_pre = zini
    elif tadj_previous >= params["GDDays_ToMaxRooting"]:
        zr_pot_pre = params["RootMax"]
    else:
        power_root_expansion = np.exp(
            (10 / params["RootShape"])
            * np.log((tadj_previous - params["half_GDDays_ToEmergence"]) / (params["GDDays_ToMaxRooting"] - params["half_GDDays_ToEmergence"]))
        )
        zr_pot_pre = zini + (params["RootMax"] - zini) * power_root_expansion
    if zr_pot_pre < params["RootMin"]:
        zr_pot_pre = params["RootMin"]

    if tadj <= params["half_GDDays_ToEmergence"]:
        zr_pot = zini
    elif tadj >= params["GDDays_ToMaxRooting"]:
        zr_pot = params["RootMax"]
    else:
        power_root_expansion = np.exp(
            (10 / params["RootShape"])
            * np.log((tadj - params["half_GDDays_ToEmergence"]) / (params["GDDays_ToMaxRooting"] - params["half_GDDays_ToEmergence"]))
        )
        zr_pot = zini + (params["RootMax"] - zini) * power_root_expansion
    if zr_pot < params["RootMin"]:
        zr_pot = params["RootMin"]
    dzr = zr_pot - zr_pot_pre

    z_profile = params["Z_profile"]
    if zr_pot > params["RootMin"]:
        layeri = 1
        l_idx = np.argwhere(np.array(z_profile.Layer) == layeri).flatten()
        zsoil = z_profile.dz[l_idx].sum()
        while (round(zsoil, 2) <= params["RootMin"]) and (layeri < params["Soil_nLayer"]):
            layeri = layeri + 1
            l_idx = np.argwhere(np.array(z_profile.Layer) == layeri).flatten()
            zsoil = zsoil + z_profile.dz[l_idx].sum()
        soil_layer_dz = z_profile.dz[l_idx].sum()
        layer_comp = l_idx[0]
        zr_adj = params["RootMin"]
        zr_remain = zr_pot - params["RootMin"]
        deltaz = zsoil - params["RootMin"]
        end_prof = False
        while end_prof == False:
            zr_test = zr_adj + (zr_remain * (z_profile.Pene[layer_comp] / 100))
            if (layeri == params["Soil_nLayer"]) or (z_profile.Pene[layer_comp] == 0) or (zr_test <= zsoil):
                zr_out = zr_test
                end_prof = True
            else:
                zr_adj = zsoil
                zr_remain = zr_remain - (deltaz / (z_profile.Pene[layer_comp] / 100))
                layeri = layeri + 1
                l_idx = np.argwhere(np.array(z_profile.Layer) == layeri).flatten()
                layer_comp = l_idx[0]
                soil_layer_dz = z_profile.dz[l_idx].sum()
                zsoil = zsoil + soil_layer_dz
                deltaz = soil_layer_dz
        zr_res = zr_out
    else:
        zr_res = zr_pot

    if zr_pot_pre > params["RootMin"]:
        layeri = 1
        l_idx = np.argwhere(np.array(z_profile.Layer) == layeri).flatten()
        zsoil = z_profile.dz[l_idx].sum()
        while (round(zsoil, 2) <= params["RootMin"]) and (layeri < params["Soil_nLayer"]):
            layeri = layeri + 1
            l_idx = np.argwhere(np.array(z_profile.Layer) == layeri).flatten()
            zsoil = zsoil + z_profile.dz[l_idx].sum()
        soil_layer_dz = z_profile.dz[l_idx].sum()
        layer_comp = l_idx[0]
        zr_adj = params["RootMin"]
        zr_remain = zr_pot_pre - params["RootMin"]
        deltaz = zsoil - params["RootMin"]
        end_prof = False
        while end_prof == False:
            zr_test = zr_adj + (zr_remain * (z_profile.Pene[layer_comp] / 100))
            if (layeri == params["Soil_nLayer"]) or (z_profile.Pene[layer_comp] == 0) or (zr_test <= zsoil):
                zr_out = zr_test
                end_prof = True
            else:
                zr_adj = zsoil
                zr_remain = zr_remain - (deltaz / (z_profile.Pene[layer_comp] / 100))
                layeri = layeri + 1
                l_idx = np.argwhere(np.array(z_profile.Layer) == layeri).flatten()
                layer_comp = l_idx[0]
                soil_layer_dz = z_profile.dz[l_idx].sum()
                zsoil = zsoil + soil_layer_dz
                deltaz = soil_layer_dz
        zr_res_pre = zr_out
    else:
        zr_res_pre = zr_pot_pre
    dzr = zr_res - zr_res_pre

    if values["Tr_ratio"] < 0.9999:
        if params["fshape_root_ws"] >= 0:
            dzr = dzr * values["Tr_ratio"]
        else:
            f_adj = (np.exp(values["Tr_ratio"] * params["fshape_root_ws"]) - 1) / (
                np.exp(params["fshape_root_ws"]) - 1
            )
            dzr = dzr * f_adj

    if dzr > 0.001:
        p_zexp = params["P_up_stomata"] + ((1 - params["P_up_stomata"]) / 2)
        zi_tmp = float(zr_pre + dzr)
        idx = np.argwhere(np.array(z_profile.dzsum) >= np.round(zi_tmp, 5)).flatten()[0]
        tawprof = z_profile.th_FC[idx] - z_profile.th_WP[idx]
        th_thr = z_profile.th_FC[idx] - (p_zexp * tawprof)
        if values["Compartment_WaterContent"][idx] < th_thr:
            if values["Compartment_WaterContent"][idx] <= z_profile.th_WP[idx]:
                dzr = 0
            else:
                wrel = (z_profile.th_FC[idx] - values["Compartment_WaterContent"][idx]) / tawprof
                drel = 1 - ((1 - wrel) / (1 - p_zexp))
                ks_tmp = 1 - ((np.exp(drel * params["KsShapeFactor_Stomata"]) - 1) / (np.exp(params["KsShapeFactor_Stomata"]) - 1))
                dzr = dzr * ks_tmp

    if (values["CCiActual"] <= 0) and (values["CC_NoWaterStress"] > 0.5):
        dzr = 0

    if values["germination"] == False:
        dzr = 0

    zr = float(zr_pre + dzr)
    if zr > params["RootMax"]:
        zr = params["RootMax"]

    if zr < zr_pot:
        s_cor = (2 * (zr_pot / zr) * ((params["SxTop"] + params["SxBot"]) / 2) - params["SxTop"]) / params["SxBot"]
        if values["SumWaBal_Tpot"] > 0:
            s_cor = s_cor * (values["SumWaBal_Tact"] / values["SumWaBal_Tpot"])
            if s_cor < 1:
                s_cor = 1
    else:
        s_cor = 1

    if (params["water_table"] == True) and (params["z_WT"] > 0):
        if zr > params["z_WT"]:
            zr = params["z_WT"]
            if zr < params["RootMin"]:
                zr = params["RootMin"]

    values["Zr"] = zr
    values["S_cor"] = s_cor
    values["Zr_pre"] = zr_pre
    values["Zr_Pot"] = zr_pot
    values["Zr_Pot_pre"] = zr_pot_pre
    values["dZr"] = dzr
    return state
