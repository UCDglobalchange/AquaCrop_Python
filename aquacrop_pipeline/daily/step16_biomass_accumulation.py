"""Daily Step 16: biomass accumulation."""

STEP_NUMBER = 16
STEP_NAME = "Biomass accumulation"
UPDATED_STATE = ("B", "B_NS", "WPadj", "dB")


def run(state, context, outputs=None):
    """Run Daily Step 16."""
    values = state.values
    params = context.values

    if values["growing_season"] == True:
        hit = values["DAP"] + 1 - values["DelayedDays"] - params["DaysToFlowering"]
        if (params["CropType"] == 2 or params["CropType"] == 3) and values["HIref"] > 0:
            if params["crop_determinacy"] == True:
                fswitch = values["PctLagPhase"] / 100
            else:
                if hit < (params["GDDays_YieldFormation"] / 3):
                    fswitch = hit / (params["DaysYieldFormation"] / 3)
                else:
                    fswitch = 1
            wpadj = params["WP"] * (
                1 - (1 - params["WPy"] / 100) * fswitch
            )
        else:
            wpadj = params["WP"]
        wpadj = wpadj * (1 + params["ftype"] * (params["fCO2"] - 1))
        tr_pot_for_b = params["Kctrx_NS"] * values["CC_Adjusted_NoWaterStress"] * params["ETo_today"] * params["KsCold"]
        if params["ETo_today"] > 0:
            db_ns = wpadj * (tr_pot_for_b / params["ETo_today"])
            db = wpadj * (values["Tr"] / params["ETo_today"])
        else:
            db_ns = 0
            db = 0
        values["B"] = values["B"] + db
        values["B_NS"] = values["B_NS"] + db_ns
        values["WPadj"] = wpadj
        values["dB"] = db
        values["dB_NS"] = db_ns
    return state
