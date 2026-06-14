"""Daily Step 10: update growth stage."""

STEP_NUMBER = 10
STEP_NAME = "Update growth stage"
UPDATED_STATE = ("GrowthStage",)


def run(state, context, outputs=None):
    """Run Daily Step 10."""
    if state.values["growing_season"] == True:
        tadj = state.values["GDD_now"] - state.values["Delayed_GDDays"]
        state.values["GrowthStage"] = context.values["growth_stage"](
            tadj,
            context.values["GDD_Canopy10pct"],
            context.values["GDDays_ToMaxCanopy"],
            context.values["GDDays_ToSenescence"],
        )
    else:
        state.values["GrowthStage"] = 0
    return state
