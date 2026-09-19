"""Daily Step 6: irrigation."""

STEP_NUMBER = 6
STEP_NAME = "Irrigation"
UPDATED_STATE = ("Irr", "Irr_cum", "irrigation demand/application state")


def run(state, context, outputs=None):
    """Run Daily Step 6."""
    values = state.values
    params = context.values

    if values["growing_season"] == True:
        (
            _,
            _dr_zt,
            dr_rz,
            _taw_zt,
            taw_rz,
            th_rz_act,
            _th_rz_s,
            th_rz_fc,
            _th_rz_wp,
            _th_rz_dry,
            _th_rz_aer,
            _,
            _,
            _,
            _,
            _,
        ) = params["root_zone_WC"](
            params["Z_profile"],
            float(values["Zr"]),
            values["Compartment_WaterContent"],
            params["Soil_top_layer"],
            float(params["RootMin"]),
            params["AnaeroPoint"],
        )

        dr = dr_rz
        taw = taw_rz

        if th_rz_act > th_rz_fc:
            rootdepth = max(values["Zr"], params["RootMin"])
            abv_fc = (th_rz_act - th_rz_fc) * 1000 * rootdepth
        else:
            abv_fc = 0
        Precp_today = params["Precp"][params["day"] - 1]
        wc_adj = (
            values["Tr_pot_irri"]
            + values["EPot"]
            - Precp_today
            + values["Runoff"]
            - abv_fc
        )

        depletion = dr + wc_adj
        taw_value = taw
        growth_stage = params["growth_stage"](
            values["GDD_now"] - values["Delayed_GDDays"],
            params["GDD_Canopy10pct"],
            params["GDDays_ToMaxCanopy"],
            params["GDDays_ToSenescence"],
        )

        if values["DAP"] == 1:
            growth_stage = 1

        if values["IrrMethod"] == 0:
            irr = 0
        elif values["IrrMethod"] == 1:
            dr = depletion / taw_value
            index = int(growth_stage) - 1
            if dr > 1 - params["SMT"][index] / 100:
                irr_req = max(0, depletion)
                eff_adj = ((100 - params["Irr_efficiency"]) + 100) / 100
                irr_req = irr_req * eff_adj
                irr = min(params["MaxIrr"], irr_req)
            else:
                irr = 0
        elif values["IrrMethod"] == 2:
            dr = depletion
            n_days = values["DAP"] + 1
            if n_days % params["IrrInterval"] == 0:
                irr_req = max(0, dr)
                eff_adj = ((100 - params["Irr_efficiency"]) + 100) / 100
                irr_req = irr_req * eff_adj
                irr = min(params["MaxIrr"], irr_req)
            else:
                irr = 0
        elif values["IrrMethod"] == 3:
            irr = params["Irr_Schedule"][values["DAP"]]
            assert irr >= 0
            irr = min(params["MaxIrr"], irr)
        elif values["IrrMethod"] == 4:
            irr = 0
        elif values["IrrMethod"] == 5:
            irr = min(params["MaxIrr"], params["Irr_depth"])
        else:
            irr = 0

        irr = max(0, irr)
        if values["Irr_cum"] + irr > params["MaxIrrSeason"]:
            rr = max(0, params["MaxIrrSeason"] - values["Irr_cum"])
            irr = max(0, params["MaxIrrSeason"] - values["Irr_cum"])
            values["rr"] = rr
        values["Irr_cum"] = values["Irr_cum"] + irr
        values["Irr"] = irr
        values["Depletion"] = depletion
        values["TAW"] = taw_value
        values["GrowthStage"] = growth_stage
    else:
        values["Irr"] = 0
        values["Irr_cum"] = 0
        values["Depletion"] = 0
        values["TAW"] = 0
    return state
