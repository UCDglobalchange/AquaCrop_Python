"""Daily Step 9: check germination."""

import numpy as np

STEP_NUMBER = 9
STEP_NAME = "Check germination"
UPDATED_STATE = ("germination", "Delayed_GDDays", "DelayedDays", "Protected_Seed")


def run(state, context, outputs=None):
    """Run Daily Step 9."""
    values = state.values
    params = context.values

    if values["growing_season"] == True:
        if values["germination"] == False:
            wr = 0
            wr_fc = 0
            wr_wp = 0
            z_profile = params["Z_profile"]
            comp_sto = np.argwhere(np.array(z_profile.dzsum) >= params["RootMin"]).flatten()[0]
            for ii in range(comp_sto + 1):
                if z_profile.dzsum[ii] > params["RootMin"]:
                    factor = 1 - ((z_profile.dzsum[ii] - params["RootMin"]) / z_profile.dz[ii])
                else:
                    factor = 1
                wr = wr + factor * 1000 * values["Compartment_WaterContent"][ii] * z_profile.dz[ii]
                wr_fc = wr_fc + factor * 1000 * z_profile.th_FC[ii] * z_profile.dz[ii]
                wr_wp = wr_wp + factor * 1000 * z_profile.th_WP[ii] * z_profile.dz[ii]
            if wr < 0:
                wr = 0
            wc_prop = 1 - ((wr_fc - wr) / (wr_fc - wr_wp))
            if wc_prop >= params["WC_Germ_Thr"]:
                values["germination"] = True
                if params["Seedling"] == True:
                    values["Protected_Seed"] = True
                else:
                    values["Protected_Seed"] = False
            else:
                values["Delayed_GDDays"] = values["Delayed_GDDays"] + params["GDD_daily"][values["DAP"]]
                values["DelayedDays"] = values["DelayedDays"] + 1
                values["Protected_Seed"] = False
    else:
        values["germination"] = False
        values["Protected_Seed"] = False
    return state
