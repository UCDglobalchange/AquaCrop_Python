"""Finalize one AquaCrop daily simulation step."""


def run(state, context, outputs):
    """Compute daily yield, update irrigation totals, and store outputs."""
    values = state.values
    params = context.values
    out = outputs.values
    day_idx = params["day"] - 1

    if values["growing_season"] == True:
        values["Yield"] = (values["B"] / 100) * values["harvest_index_adj"] * params["Fert_stress_GGCMI"]
        if values["GDD_now"] >= params["GDDays_ToMaturity"]:
            values["crop_mature"] = True
    else:
        values["Yield"] = 0

    (
        values["Wr"],
        values["water_root_depletion_Zt"],
        values["water_root_depletion_Rz"],
        values["TAW_Zt"],
        values["TAW_Rz"],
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
        values["Zr"],
        values["Compartment_WaterContent"],
        params["Soil_top_layer"],
        params["RootMin"],
        params["AnaeroPoint"],
    )

    values["IrrNet"] = values["IrrNet"] + values["PreIrr_amount"]
    values["Irr_net_cum"] = values["Irr_net_cum"] + values["PreIrr_amount"]
    if values["growing_season"] == True:
        if values["IrrMethod"] == 4:
            values["IrrDay"] = values["IrrNet"]
            values["IrrTot"] = values["Irr_net_cum"]
        else:
            values["IrrDay"] = values["Irr"]
            values["IrrTot"] = values["Irr_cum"]
    else:
        values["IrrDay"] = 0
        values["IrrTot"] = 0
        values["Depletion"] = values["water_root_depletion_Rz"]
        values["taw"] = values["TAW_Rz"]

    if (
        values["growing_season"] == True
        and values["DAP"] - values["DelayedDays"] > values["DaysToEmergence"]
        and params["roundc"](values["CCiActual"] * 1000) <= 0
    ):
        values["No_More_Crop"] = True

    out["CCiActual_sum"][day_idx] = values["CCiActual"]
    out["B_sum"][day_idx] = values["B"]
    out["HI_sum"][day_idx] = values["harvest_index_adj"]
    out["Yield_sum"][day_idx] = values["Yield"]
    out["Zr_sum"][day_idx] = values["Zr"]
    out["Tr_sum"][day_idx] = values["Tr"]
    out["Compartment_WaterContent_sum"][day_idx, :] = values["Compartment_WaterContent"]
    out["EvaP_sum"][day_idx] = values["EAct"]
    out["CC_NoWaterStress_sum"][day_idx] = values["CC_NoWaterStress"]
    out["TimeEarlySenescence_sum"][day_idx] = values["TimeEarlySenescence"]
    out["Tr_ratio_sum"][day_idx] = values["Tr_ratio"]
    out["Wr_sum"][day_idx] = values["Wr"]
    return state

