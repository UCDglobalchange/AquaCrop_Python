"""Daily Step 7: infiltration."""

STEP_NUMBER = 7
STEP_NAME = "Infiltration"
UPDATED_STATE = ("Compartment_WaterContent", "DeepPerc", "runoff", "surface_storage")


def run(state, context, outputs=None):
    """Run Daily Step 7."""
    import numpy as np

    values = state.values
    params = context.values
    z_profile = params["Z_profile"]

    surface_storage_ini = np.copy(values["surface_storage"])
    Compartment_WaterContent_initial = np.copy(values["Compartment_WaterContent"])
    thnew = np.copy(values["Compartment_WaterContent"])
    soil_n_comp = thnew.shape[0]
    infl = max(values["Infl"], 0)
    if values["growing_season"] == True:
        infl = infl + (values["Irr"] * params["Irr_efficiency"] / 100)
    assert infl >= 0

    if params["FieldMngt_Bunds"]:
        if params["Management_BundHeight"] > 0.001:
            infl_tot = infl + values["surface_storage"]
            if infl_tot > 0:
                if infl_tot > z_profile.Ksat[0]:
                    to_store = z_profile.Ksat[0]
                    values["surface_storage"] = infl_tot - z_profile.Ksat[0]
                else:
                    to_store = infl_tot
                    values["surface_storage"] = 0

                if values["surface_storage"] > (params["Management_BundHeight"] * 1000):
                    runoff_ini = values["surface_storage"] - (params["Management_BundHeight"] * 1000)
                    values["surface_storage"] = params["Management_BundHeight"] * 1000
                else:
                    runoff_ini = 0
            else:
                to_store = 0
                runoff_ini = 0
        else:
            to_store = infl
            runoff_ini = 0
    elif params["FieldMngt_Bunds"] == False:
        if infl > z_profile.Ksat[0]:
            to_store = z_profile.Ksat[0]
            runoff_ini = infl - z_profile.Ksat[0]
        else:
            to_store = infl
            runoff_ini = 0
        values["surface_storage"] = 0
        runoff_ini = runoff_ini + surface_storage_ini

    ii = -1
    runoff_tmp = 0
    flux_out = values["FluxOut"]
    tau = values["tau"]
    th_fc_adj = values["th_FC_adj"]
    if to_store > 0:
        while (to_store > 0) and (ii < soil_n_comp - 1):
            ii = ii + 1
            dthdt_s = tau[ii] * (z_profile.th_SAT[ii] - z_profile.th_FC[ii])
            factor = z_profile.Ksat[ii] / (dthdt_s * 1000 * z_profile.dz[ii])
            dthdt0 = to_store / (1000 * z_profile.dz[ii])

            if dthdt0 < dthdt_s:
                if dthdt0 <= 0:
                    theta0 = th_fc_adj[ii]
                else:
                    a_value = 1 + (
                        (dthdt0 * (np.exp(z_profile.th_SAT[ii] - z_profile.th_FC[ii]) - 1))
                        / (tau[ii] * (z_profile.th_SAT[ii] - z_profile.th_FC[ii]))
                    )
                    theta0 = z_profile.th_FC[ii] + np.log(a_value)

                if theta0 > z_profile.th_SAT[ii]:
                    theta0 = z_profile.th_SAT[ii]
                elif theta0 <= th_fc_adj[ii]:
                    theta0 = th_fc_adj[ii]
                    dthdt0 = 0
            else:
                theta0 = z_profile.th_SAT[ii]
                dthdt0 = dthdt_s

            drainmax = factor * dthdt0 * 1000 * z_profile.dz[ii]
            drainage = drainmax + flux_out[ii]
            if drainage > z_profile.Ksat[ii]:
                drainmax = z_profile.Ksat[ii] - flux_out[ii]

            diff = theta0 - Compartment_WaterContent_initial[ii]
            if diff > 0:
                thnew[ii] = thnew[ii] + (to_store / (1000 * z_profile.dz[ii]))
                if thnew[ii] > theta0:
                    to_store = (thnew[ii] - theta0) * 1000 * z_profile.dz[ii]
                    thnew[ii] = theta0
                else:
                    to_store = 0

            flux_out[ii] = flux_out[ii] + to_store
            excess = to_store - drainmax
            if excess < 0:
                excess = 0

            to_store = to_store - excess

            if excess > 0:
                precomp = ii + 1
                while (excess > 0) and (precomp != 0):
                    precomp = precomp - 1
                    flux_out[precomp] = flux_out[precomp] - excess
                    thnew[precomp] = thnew[precomp] + (excess / (z_profile.dz[precomp] * 1000))
                    if thnew[precomp] > z_profile.th_SAT[precomp]:
                        excess = (thnew[precomp] - z_profile.th_SAT[precomp]) * 1000 * z_profile.dz[precomp]
                        thnew[precomp] = z_profile.th_SAT[precomp]
                    else:
                        excess = 0

                if excess > 0:
                    runoff_tmp = runoff_tmp + excess

        deep_perc_tmp = to_store
    else:
        deep_perc_tmp = 0
        runoff_tmp = 0

    runoff_tmp = runoff_tmp + runoff_ini

    if runoff_tmp > runoff_ini:
        if params["FieldMngt_Bunds"]:
            if params["Management_BundHeight"] > 0.001:
                values["surface_storage"] = values["surface_storage"] + (runoff_tmp - runoff_ini)
                if values["surface_storage"] > (params["Management_BundHeight"] * 1000):
                    runoff_tmp = runoff_ini + (values["surface_storage"] - (params["Management_BundHeight"] * 1000))
                    values["surface_storage"] = params["Management_BundHeight"] * 1000
                else:
                    runoff_tmp = runoff_ini

    values["Compartment_WaterContent"] = thnew
    values["DeepPerc"] = deep_perc_tmp + values["DeepPerc"]
    values["Infl"] = infl - runoff_tmp
    values["Runoff"] = runoff_tmp + values["Runoff"]
    values["FluxOut"] = flux_out
    return state
