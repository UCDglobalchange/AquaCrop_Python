"""Daily Step 15: reference harvest index without stress."""

import numpy as np

STEP_NUMBER = 15
STEP_NAME = "Reference harvest index without stress"
UPDATED_STATE = ("HIref", "YieldForm", "PctLagPhase", "HI_final")


def run(state, context, outputs=None):
    """Run Daily Step 15."""
    values = state.values
    params = context.values

    if values["growing_season"] == True:
        hi_final = values["HI_final"]
        t_adj = values["DAP"] + 1 - values["DelayedDays"]
        if t_adj > params["DaysToFlowering"]:
            yield_form = True
        else:
            yield_form = False
        hit = values["DAP"] + 1 - values["DelayedDays"] - params["DaysToFlowering"] - 1
        if hit <= 0:
            hiref = 0
            pct_lag_phase = 0
        else:
            if ((params["CropType"] == 1) or (params["CropType"] == 4)) and params["plant_Regrowth"] == False:
                hiref = params["HIo"]
                pct_lag_phase = 100
            else:
                if hit < params["tLinSwitch"]:
                    pct_lag_phase = 100 * (hit / params["tLinSwitch"])
                    hiref = (params["HIini"] * params["HIo"]) / (
                        params["HIini"]
                        + (params["HIo"] - params["HIini"]) * np.exp(-params["HIGC"] * hit)
                    )
                else:
                    pct_lag_phase = 100
                    if params["CropType"] == 1 or params["CropType"] == 3 or params["CropType"] == 4:
                        hiref = (params["HIini"] * params["HIo"]) / (
                            params["HIini"]
                            + (params["HIo"] - params["HIini"]) * np.exp(-params["HIGC"] * hit)
                        )
                        if hiref >= 0.9799 * params["HIo"]:
                            hiref = params["HIo"]
                    else:
                        hiref = (params["HIini"] * params["HIo"]) / (
                            params["HIini"]
                            + (params["HIo"] - params["HIini"])
                            * np.exp(-params["HIGC"] * params["tLinSwitch"])
                        )
                        hiref = hiref + (params["dHILinear"] * (hit - params["tLinSwitch"]))
                if hiref > params["HIo"]:
                    hiref = params["HIo"]
                elif hiref <= params["HIini"] + 0.004:
                    hiref = 0
                elif params["HIo"] - hiref < 0.004:
                    hiref = params["HIo"]
            t_max = round(params["DaysYieldFormation"])
            if (
                (hi_final == params["HIo"])
                and (hit <= t_max)
                and (values["CCiActual"] + params["epsilon_0"] <= params["PercCCxHIfinal"])
                and (values["CCxWithered"] > params["epsilon_0"])
                and (values["CCiActual"] < values["CCxWithered"])
                and (params["CropType"] != 1)
                and (params["CropType"] != 4)
            ):
                hi_final = round(hiref * 100) / 100
            if hiref > hi_final:
                hiref = hi_final
        values["YieldForm"] = yield_form
        values["HIref"] = hiref
        values["PctLagPhase"] = pct_lag_phase
        values["HI_final"] = hi_final
    else:
        values["HIref"] = 0
    return state
