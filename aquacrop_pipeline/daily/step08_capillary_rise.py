"""Daily Step 8: capillary rise."""

import numpy as np

STEP_NUMBER = 8
STEP_NAME = "Capillary rise"
UPDATED_STATE = ("Compartment_WaterContent", "CrTot")


def _capillary_limit(z_wt, z_bot_mid, ksat, Soil_CRa, Soil_CRb):
    if ksat > 0 and z_wt > 0 and (z_wt - z_bot_mid) < 4:
        if z_bot_mid >= z_wt:
            return 99
        cr_lim = np.exp((np.log(z_wt - z_bot_mid) - Soil_CRb) / Soil_CRa)
        if cr_lim > 99:
            cr_lim = 99
        return cr_lim
    return 0


def run(state, context, outputs=None):
    """Run Daily Step 8."""
    values = state.values
    params = context.values

    Compartment_WaterContent = values["Compartment_WaterContent"]
    if values["water_table"] == False:
        values["CrTot"] = 0
        values["Compartment_WaterContent"] = Compartment_WaterContent
        return state

    z_profile = params["Z_profile"]
    z_wt = params["z_WT"]
    Soil_CRa = params["Soil_CRa"]
    Soil_CRb = params["Soil_CRb"]
    cr_power_x = params["CR_power_x"]
    th_fc_adj = params["th_FC_adj"]
    flux_out = values["FluxOut"]

    z_bot = np.array(z_profile.dzsum)[-1]
    z_bot_mid = np.array(z_profile.zMid)[-1]
    cr_max = _capillary_limit(
        z_wt,
        z_bot_mid,
        np.array(z_profile.Ksat)[-1],
        Soil_CRa[-1],
        Soil_CRb[-1],
    )

    compi = len(z_profile.dz) - 1
    w_cr = 0
    while cr_max * 1000 > 0 and compi > -1 and flux_out[compi] * 1000 == 0:
        if Compartment_WaterContent[compi] >= z_profile.th_WP[compi] and cr_power_x > 0:
            df = 1 - (((Compartment_WaterContent[compi] - z_profile.th_WP[compi]) / (th_fc_adj[compi] - z_profile.th_WP[compi])) ** cr_power_x)
            if df > 1:
                df = 1
            elif df < 0:
                df = 0
        else:
            df = 1

        th_thr = (z_profile.th_WP[compi] + z_profile.th_FC[compi]) / 2
        if Compartment_WaterContent[compi] < th_thr:
            if Compartment_WaterContent[compi] <= z_profile.th_WP[compi] or th_thr <= z_profile.th_WP[compi]:
                wet_rel = 0
            else:
                wet_rel = (Compartment_WaterContent[compi] - z_profile.th_WP[compi]) / (th_thr - z_profile.th_WP[compi])
        else:
            wet_rel = 1

        dth = th_fc_adj[compi] - Compartment_WaterContent[compi]
        if dth > 0 and (z_bot - z_profile.dz[compi]) / 2 < z_wt:
            dth_max = wet_rel * df * cr_max / (1000 * z_profile.dz[compi])
            if dth >= dth_max:
                Compartment_WaterContent[compi] = Compartment_WaterContent[compi] + dth_max
                cr_comp = dth_max * 1000 * z_profile.dz[compi]
                cr_max = 0
            else:
                Compartment_WaterContent[compi] = th_fc_adj[compi]
                cr_comp = dth * 1000 * z_profile.dz[compi]
                cr_max = wet_rel * cr_max - cr_comp
            w_cr = w_cr + cr_comp

        z_bot = z_bot - z_profile.dz[compi]
        compi = compi - 1
        if compi > -1:
            z_bot_mid = z_bot - (z_profile.dz[compi] / 2)
            cr_lim = _capillary_limit(z_wt, z_bot_mid, z_profile.Ksat[compi], Soil_CRa[compi], Soil_CRb[compi])
            if cr_max > cr_lim:
                cr_max = cr_lim

    values["CrTot"] = w_cr
    values["Compartment_WaterContent"] = Compartment_WaterContent
    return state
