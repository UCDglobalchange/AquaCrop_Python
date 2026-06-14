"""Daily Step 3: pre-irrigation."""

import numpy as np

STEP_NUMBER = 3
STEP_NAME = "Pre-irrigation"
UPDATED_STATE = ("PreIrr_amount", "Compartment_WaterContent")


def run(state, context, outputs=None):
    """Run Daily Step 3."""
    values = state.values
    params = context.values

    if values["growing_season"] == True:
        if (values["IrrMethod"] != 4) or (values["DAP"] != 0):
            values["PreIrr_amount"] = 0
        else:
            z_profile = params["Z_profile"]
            rootdepth = round(max(values["Zr"], params["RootMin"]), 2)
            comp_rz = np.argwhere(np.array(z_profile.dzsum) >= rootdepth).flatten()[0]
            pre_irr_amount = 0
            for ii in range(int(comp_rz)):
                th_crit = z_profile.th_FC[ii] - (
                    (params["NetIrrSMT"] / 100)
                    * params["crop_p_up"][1]
                    * (z_profile.th_FC[ii] - z_profile.th_WP[ii])
                )
                if values["Compartment_WaterContent"][ii] < th_crit:
                    pre_irr_amount = pre_irr_amount + (
                        (th_crit - values["Compartment_WaterContent"][ii]) * 1000 * z_profile.dz[ii]
                    )
                    values["Compartment_WaterContent"][ii] = th_crit
            values["PreIrr_amount"] = pre_irr_amount
    else:
        values["PreIrr"] = False
        values["PreIrr_amount"] = 0
    return state
