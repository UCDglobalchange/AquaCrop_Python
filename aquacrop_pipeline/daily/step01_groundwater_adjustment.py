"""Daily Step 1: adjust soil water near shallow groundwater."""

import numpy as np

STEP_NUMBER = 1
STEP_NAME = "Adjust soil water near shallow groundwater"
UPDATED_STATE = ("Compartment_WaterContent", "th_FC_adj")


def run(state, context, outputs=None):
    """Run Daily Step 1.

    Calculation code remains in the original AquaCrop_model until this step is
    extracted with regression checks.
    """
    values = state.values
    params = context.values
    z_profile = values["Z_profile"]

    if values["water_table"] == True:
        th_sat = z_profile.th_SAT
        th_fc = z_profile.th_FC
        dz_centroid_to_wc = np.zeros((params["dz_num"]))
        dz_centroid_to_wc[0] = params["z_WT"] - params["dz"][0] / 2
        z_mid = z_profile.zMid
        for z in range(1, params["dz_num"]):
            dz_centroid_to_wc[z] = params["z_WT"] - z_mid[z]

        if len(z_mid[z_mid >= params["z_WT"]]) == 0:
            pass
        else:
            idx = np.argwhere(np.array(z_mid >= params["z_WT"])).flatten()[0]
            for z in range(idx, params["dz_num"]):
                values["Compartment_WaterContent"][z] = th_sat[z]

        th_fc_adj = np.zeros(params["dz_num"])
        x_adj_fc = np.zeros(params["dz_num"])
        delta_th_fc = np.zeros((params["dz_num"]))
        for z in range(0, params["dz_num"]):
            x_adj_fc[z] = (
                1
                if (th_fc[z] * 100) <= 10
                else 2
                if (th_fc[z] * 100) >= 30
                else (10 ** (2 + 0.3 * ((th_fc[z] - 10) / 20))) / 100
            )

            if dz_centroid_to_wc[z] >= x_adj_fc[z]:
                pass
            elif z_mid[z] >= params["z_WT"]:
                th_fc_adj[z] = th_sat[z]
            else:
                delta_th_fc[z] = ((th_sat[z] - th_fc[z]) / (x_adj_fc[z] ** 2)) * (
                    (x_adj_fc[z] - dz_centroid_to_wc[z]) ** 2
                )
        values["th_FC_adj"] = delta_th_fc + th_fc
    else:
        values["th_FC_adj"] = z_profile.th_FC
    return state
