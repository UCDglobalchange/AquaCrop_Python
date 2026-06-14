"""Daily Step 14: groundwater inflow."""

import numpy as np

STEP_NUMBER = 14
STEP_NAME = "Groundwater inflow"
UPDATED_STATE = ("GwIn",)


def run(state, context, outputs=None):
    """Run Daily Step 14."""
    values = state.values
    gw_in = 0
    if values["wt_in_soil"] == True:
        z_profile = values["Z_profile"]
        idx = np.argwhere(np.array(z_profile.zMid) >= values["z_WT"]).flatten()[0]
        for ii in range(idx, values["Soil_nComp"]):
            if values["Compartment_WaterContent"][ii] < z_profile.th_SAT[ii]:
                dth = z_profile.th_SAT[ii]
                gw_in = gw_in + (dth * 1000 * z_profile.dz[ii])

    values["GwIn"] = gw_in
    return state
