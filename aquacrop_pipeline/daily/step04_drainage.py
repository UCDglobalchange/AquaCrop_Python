"""Daily Step 4: drainage."""

import numpy as np

STEP_NUMBER = 4
STEP_NAME = "Drainage"
UPDATED_STATE = ("Compartment_WaterContent", "DeepPerc", "FluxOut")


def run(state, context, outputs=None):
    """Run Daily Step 4."""
    values = state.values
    params = context.values
    z_profile = params["Z_profile"]
    Compartment_WaterContent = values["Compartment_WaterContent"]
    th_fc_adj = values["th_FC_adj"]
    roundc_int32 = params["roundc_int32"]

    thnew = np.zeros(Compartment_WaterContent.shape[0])
    flux_out = np.zeros(Compartment_WaterContent.shape[0])
    tau = np.zeros(Compartment_WaterContent.shape[0])
    for i in range(tau.shape[0]):
        tau_tmp = (
            roundc_int32(100 * 0.0866 * (z_profile.Ksat[i] ** 0.35))
            if 100 * 0.0866 * (z_profile.Ksat[i] ** 0.35) <= 100
            else 100
        )
        tau[i] = tau_tmp / 100

    drainsum = 0

    for ii in range(Compartment_WaterContent.shape[0]):
        cth_fc = z_profile.th_FC[ii]
        cth_s = z_profile.th_SAT[ii]
        ctau = tau[ii]
        cdz = z_profile.dz[ii]
        cdzsum = z_profile.dzsum[ii]
        cksat = z_profile.Ksat[ii]

        if Compartment_WaterContent[ii] <= th_fc_adj[ii]:
            dthdt = 0
        elif Compartment_WaterContent[ii] >= cth_s:
            dthdt = ctau * (cth_s - cth_fc)
            if (Compartment_WaterContent[ii] - dthdt) < th_fc_adj[ii]:
                dthdt = Compartment_WaterContent[ii] - th_fc_adj[ii]
        else:
            dthdt = ctau * (cth_s - cth_fc) * (
                (np.exp(Compartment_WaterContent[ii] - cth_fc) - 1) / (np.exp(cth_s - cth_fc) - 1)
            )
            if (Compartment_WaterContent[ii] - dthdt) < th_fc_adj[ii]:
                dthdt = Compartment_WaterContent[ii] - th_fc_adj[ii]

        draincomp = dthdt * cdz * 1000
        excess = 0
        prethick = cdzsum - cdz
        drainmax = dthdt * 1000 * prethick
        if drainsum <= drainmax:
            drainability = True
        else:
            drainability = False

        if drainability == True:
            thnew[ii] = Compartment_WaterContent[ii] - dthdt
            drainsum = drainsum + draincomp
            if drainsum > cksat:
                excess = excess + drainsum - cksat
                drainsum = cksat
        elif drainability == False:
            dthdt = drainsum / (1000 * prethick)
            if dthdt <= 0:
                th_x = th_fc_adj[ii]
            elif ctau > 0:
                a_value = 1 + ((dthdt * (np.exp(cth_s - cth_fc) - 1)) / (ctau * (cth_s - cth_fc)))
                th_x = cth_fc + np.log(a_value)
                if th_x < th_fc_adj[ii]:
                    th_x = th_fc_adj[ii]
            else:
                th_x = cth_s + 0.01

            if th_x <= cth_s:
                thnew[ii] = Compartment_WaterContent[ii] + (drainsum / (1000 * cdz))
                if thnew[ii] > th_x:
                    drainsum = (thnew[ii] - th_x) * 1000 * cdz
                    if th_x <= th_fc_adj[ii]:
                        dthdt = 0
                    elif th_x >= cth_s:
                        dthdt = ctau * (cth_s - cth_fc)
                        if (th_x - dthdt) < th_fc_adj[ii]:
                            dthdt = th_x - th_fc_adj[ii]
                    else:
                        dthdt = ctau * (cth_s - cth_fc) * (
                            (np.exp(th_x - cth_fc) - 1) / (np.exp(cth_s - cth_fc) - 1)
                        )
                        if (th_x - dthdt) < th_fc_adj[ii]:
                            dthdt = th_x - th_fc_adj[ii]

                    drainsum = drainsum + (dthdt * 1000 * cdz)
                    if drainsum > cksat:
                        excess = excess + drainsum - cksat
                        drainsum = cksat
                    thnew[ii] = th_x - dthdt
                elif thnew[ii] > th_fc_adj[ii]:
                    if thnew[ii] <= th_fc_adj[ii]:
                        dthdt = 0
                    elif thnew[ii] >= cth_s:
                        dthdt = ctau * (cth_s - cth_fc)
                        if (thnew[ii] - dthdt) < th_fc_adj[ii]:
                            dthdt = thnew[ii] - th_fc_adj[ii]
                    else:
                        dthdt = ctau * (cth_s - cth_fc) * (
                            (np.exp(thnew[ii] - cth_fc) - 1) / (np.exp(cth_s - cth_fc) - 1)
                        )
                        if (thnew[ii] - dthdt) < th_fc_adj[ii]:
                            dthdt = thnew[ii] - th_fc_adj[ii]

                    thnew[ii] = thnew[ii] - dthdt
                    drainsum = dthdt * 1000 * cdz
                    if drainsum > cksat:
                        excess = excess + drainsum - cksat
                        drainsum = cksat
                else:
                    drainsum = 0
            elif th_x > cth_s:
                thnew[ii] = Compartment_WaterContent[ii] + (drainsum / (1000 * cdz))
                if thnew[ii] <= cth_s:
                    if thnew[ii] > th_fc_adj[ii]:
                        if thnew[ii] <= th_fc_adj[ii]:
                            dthdt = 0
                        elif thnew[ii] >= cth_s:
                            dthdt = ctau * (cth_s - cth_fc)
                            if (thnew[ii] - dthdt) < th_fc_adj[ii]:
                                dthdt = thnew[ii] - th_fc_adj[ii]
                        else:
                            dthdt = ctau * (cth_s - cth_fc) * (
                                (np.exp(thnew[ii] - cth_fc) - 1)
                                / (np.exp(cth_s - cth_fc) - 1)
                            )
                            if (thnew[ii] - dthdt) < th_fc_adj[ii]:
                                dthdt = thnew[ii] - th_fc_adj[ii]

                        thnew[ii] = thnew[ii] - dthdt
                        drainsum = dthdt * 1000 * cdz
                        if drainsum > cksat:
                            excess = excess + drainsum - cksat
                            drainsum = cksat
                    else:
                        drainsum = 0
                elif thnew[ii] > cth_s:
                    excess = (thnew[ii] - cth_s) * 1000 * cdz
                    if thnew[ii] <= th_fc_adj[ii]:
                        dthdt = 0
                    elif thnew[ii] >= cth_s:
                        dthdt = ctau * (cth_s - cth_fc)
                        if (thnew[ii] - dthdt) < th_fc_adj[ii]:
                            dthdt = thnew[ii] - th_fc_adj[ii]
                    else:
                        dthdt = ctau * (cth_s - cth_fc) * (
                            (np.exp(thnew[ii] - cth_fc) - 1)
                            / (np.exp(cth_s - cth_fc) - 1)
                        )
                        if (thnew[ii] - dthdt) < th_fc_adj[ii]:
                            dthdt = thnew[ii] - th_fc_adj[ii]

                    thnew[ii] = cth_s - dthdt
                    draincomp = dthdt * 1000 * cdz
                    drainmax = dthdt * 1000 * prethick
                    if drainmax > excess:
                        drainmax = excess
                    excess = excess - drainmax
                    drainsum = draincomp + drainmax
                    if drainsum > cksat:
                        excess = excess + drainsum - cksat
                        drainsum = cksat

        flux_out[ii] = drainsum
        if excess > 0:
            precomp = ii + 1
            while (excess > 0) and (precomp != 0):
                precomp = precomp - 1
                if precomp < ii:
                    flux_out[precomp] = flux_out[precomp] - excess
                thnew[precomp] = thnew[precomp] + (excess / (1000 * z_profile.dz[precomp]))
                if thnew[precomp] > z_profile.th_SAT[precomp]:
                    excess = (thnew[precomp] - z_profile.th_SAT[precomp]) * 1000 * z_profile.dz[precomp]
                    thnew[precomp] = z_profile.th_SAT[precomp]
                else:
                    excess = 0

    values["DeepPerc"] = drainsum
    values["Compartment_WaterContent"] = thnew
    values["FluxOut"] = flux_out
    values["tau"] = tau
    return state
