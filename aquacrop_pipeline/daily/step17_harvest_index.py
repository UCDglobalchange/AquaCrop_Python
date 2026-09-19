"""Daily Step 17: harvest index adjustment under stress."""

STEP_NUMBER = 17
STEP_NAME = "Harvest index adjustment under stress"
UPDATED_STATE = (
    "harvest_index",
    "harvest_index_adj",
    "f_pre",
    "f_post",
    "ScorAT1",
    "ScorAT2",
)


def run(state, context, outputs=None):
    """Run Daily Step 17."""
    values = state.values
    params = context.values

    if values["growing_season"] == True:
        hi_pre = values["harvest_index"]
        hi_adj_pre = values["harvest_index_adj"]
        pre_adj_pre = values["Pre_Adj"]
        hii = values["HIref"]
        temp_min = params["Tmin"][params["day"] - 1]
        temp_max = params["Tmax"][params["day"] - 1]
        (
            _,
            root_zone_depletion_zt,
            root_zone_depletion_rz,
            taw_zt,
            taw_rz,
            _,
            _,
            _,
            _,
            _,
            _,
            _,
            _,
            _,
            _,
            _,
        ) = params["root_zone_WC"](
            params["Z_profile"],
            params["Zr"],
            values["Compartment_WaterContent"],
            params["Soil_top_layer"],
            params["RootMin"],
            params["AnaeroPoint"],
        )
        if (root_zone_depletion_rz / taw_rz) <= (root_zone_depletion_zt / taw_zt):
            root_zone_depletion = root_zone_depletion_rz
            taw = taw_rz
        else:
            root_zone_depletion = root_zone_depletion_zt
            taw = taw_zt

        with_beta = True
        ks = params["water_stress"](
            params["crop_p_up"],
            params["crop_p_lo"],
            params["f_ETadj"],
            with_beta,
            params["beta"],
            params["fshape_w"],
            root_zone_depletion,
            values["TimeEarlySenescence"],
            params["ETo_today"],
            taw,
        )[0]
        ks_pol = ks[3]
        kst_pol_c = params["temperature_stress"](
            params["CropTcold"] - params["PollinationTempRange"], params["CropTcold"], temp_min
        )
        kst_pol_h = params["temperature_stress"](
            params["CropTheat"] + params["PollinationTempRange"], params["CropTheat"], temp_max
        )
        hit = values["DAP"] + 1 - values["DelayedDays"] - params["DaysToFlowering"] - 1
        if values["YieldForm"] == True and hit > 0:
            if params["CropType"] == 2 or params["CropType"] == 3:
                if pre_adj_pre == False:
                    values["Pre_Adj"] = True
                    values["f_pre"] = params["HIadj_pre_anthe"](
                        values["B"], values["B_NS"], values["CCiActual"], params["dHI_anthe"]
                    )
                if params["CropType"] == 2:
                    if hit <= params["DaysLengthFlowering"] and values["CCiActual"] > params["PercCCxHIfinal"]:
                        values["f_pol"] = params["HIadj_pol"](
                            values["CCiActual"],
                            values["f_pol"],
                            params["DaysLengthFlowering"],
                            params["PercCCxHIfinal"],
                            params["fExcess"],
                            ks_pol,
                            kst_pol_c,
                            kst_pol_h,
                            hit,
                        )
                    hi_max = values["f_pol"] * params["HIo"]
                else:
                    hi_max = params["HIo"]
                if hit > 0:
                    (
                        values["ScorAT1"],
                        values["ScorAT2"],
                        values["fpost_upp"],
                        values["fpost_dwn"],
                        values["f_post"],
                    ) = params["HIadj_post_anthe"](
                        values["DAP"] + 1,
                        values["DelayedDays"],
                        values["ScorAT1"],
                        values["ScorAT2"],
                        params["DaysToFlowering"],
                        params["DaysToSenescence"],
                        params["crop_determinacy"],
                        values["f_pre"],
                        params["HI_aCoeff"],
                        params["HI_bCoeff"],
                        values["CCiActual"],
                        ks[0],
                        ks[1],
                        values["fpost_upp"],
                        values["fpost_dwn"],
                        params["DaysLengthFlowering"],
                        params["DaysYieldFormation"],
                    )
                hi_mult = values["f_pre"] * values["f_post"]
                if hi_mult > 1 + (params["DHImax"] / 100):
                    hi_mult = 1 + (params["DHImax"] / 100)
                if hi_max >= hii:
                    values["harvest_index_adj"] = hi_mult * hii
                else:
                    values["harvest_index_adj"] = hi_mult * hi_max
            elif params["CropType"] == 1:
                values["harvest_index_adj"] = hii
        else:
            values["HI"] = hi_pre
            values["harvest_index_adj"] = hi_adj_pre
        values["harvest_index"] = hii
        values["harvest_index_adj"] = values["harvest_index_adj"]
    else:
        values["harvest_index"] = 0
        values["harvest_index_adj"] = 0
    return state
