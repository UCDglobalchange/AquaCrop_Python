"""Daily Step 5: surface runoff."""

import numpy as np

STEP_NUMBER = 5
STEP_NAME = "Surface runoff"
UPDATED_STATE = ("runoff", "infl", "day_submerged")


def run(state, context, outputs=None):
    """Run Daily Step 5."""
    values = state.values
    params = context.values

    z_profile_tmp = params["Z_profile"].copy(deep=True)
    Precp_today = params["Precp"][params["day"] - 1]
    if (params["FieldMngt_SRinhb"] == False) and (
        (params["FieldMngt_Bunds"] == False) or (params["Management_BundHeight"] < 0.001)
    ):
        values["DaysSubmerged"] = 0
        cn = params["CN"] * (1 + (params["Management_CNcorrection"] / 100))
        if params["Soil_AdjCN"] == True:
            cn1 = round(
                1.4 * (np.exp(-14 * np.log(10)))
                + (0.507 * cn)
                - (0.00374 * cn**2)
                + (0.0000867 * cn**3)
            )
            cn3 = round(
                5.6 * (np.exp(-14 * np.log(10)))
                + (2.33 * cn)
                - (0.0209 * cn**2)
                + (0.000076 * cn**3)
            )
            if cn1 <= 0:
                cn1 = 1
            elif cn1 > 100:
                cn1 = 100
            if cn3 <= 0:
                cn3 = 1
            elif cn3 > 100:
                cn3 = 100
            if cn3 < cn:
                cn3 = cn

            comp_sto_array = z_profile_tmp.dzsum[z_profile_tmp.dzsum >= params["Soil_zCN"]]
            if comp_sto_array.shape[0] == 0:
                comp_sto = int(params["Soil_nComp"])
            else:
                comp_sto = int(params["Soil_nComp"] - comp_sto_array.shape[0])

            comp_sto += 1
            xx = 0
            wrel = np.zeros(comp_sto)
            for ii in range(comp_sto):
                if z_profile_tmp.dzsum[ii] > params["Soil_zCN"]:
                    z_profile_tmp.loc[ii, "dzsum"] = params["Soil_zCN"]

                wx = 1.016 * (1 - np.exp(-4.16 * (z_profile_tmp.dzsum[ii] / params["Soil_zCN"])))
                wrel[ii] = wx - xx
                if wrel[ii] < 0:
                    wrel[ii] = 0
                elif wrel[ii] > 1:
                    wrel[ii] = 1

                xx = wx

            wet_top = 0
            for ii in range(comp_sto):
                th = max(z_profile_tmp.th_WP[ii], values["Compartment_WaterContent"][ii])
                wet_top = wet_top + (
                    wrel[ii]
                    * ((th - z_profile_tmp.th_WP[ii]) / (z_profile_tmp.th_FC[ii] - z_profile_tmp.th_WP[ii]))
                )

            if wet_top > 1:
                wet_top = 1
            elif wet_top < 0:
                wet_top = 0

            cn = round(cn1 + (cn3 - cn1) * wet_top)

        s_value = 254 * (100 / cn - 1)
        term = Precp_today - ((5 / 100) * s_value)
        if term <= 0:
            runoff = 0
            infl = Precp_today
        else:
            runoff = (term**2) / (Precp_today + (1 - (5 / 100)) * s_value)
            infl = Precp_today - runoff
    else:
        runoff = 0
        infl = Precp_today

    values["Runoff"] = runoff
    values["Infl"] = infl
    return state
