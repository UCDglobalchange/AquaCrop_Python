"""Bridge builders for preparing AquaCrop daily step calls.

These helpers move the original script's step-specific state/context assembly
out of the long daily loop one step at a time.
"""

from collections.abc import MutableMapping
from typing import Any

from . import finalize_day
from . import step01_groundwater_adjustment
from . import step02_root_development
from . import step03_pre_irrigation
from . import step04_drainage
from . import step05_surface_runoff
from . import step06_irrigation
from . import step07_infiltration
from . import step08_capillary_rise
from . import step09_germination
from . import step10_growth_stage
from . import step11_canopy_cover
from . import step12_soil_evaporation
from . import step13_transpiration
from . import step14_groundwater_inflow
from . import step15_reference_harvest_index
from . import step16_biomass_accumulation
from . import step17_harvest_index
from .context import DailyContext
from .outputs import DailyOutputs
from .simulation import DailyStepCall
from .state import DailyState


def build_step01_groundwater_adjustment_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 1 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "water_table": variables["water_table"],
                "Z_profile": variables["Z_profile"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "dz_num": variables["dz_num"],
                "z_WT": variables["z_WT"],
                "dz": variables.get("dz", variables["Z_profile"].dz),
            },
        )
        step01_groundwater_adjustment.run(step_state, step_context)
        variables["Compartment_WaterContent"] = step_state.values["Compartment_WaterContent"]
        variables["th_FC_adj"] = step_state.values["th_FC_adj"]
        return step_state

    return DailyStepCall(module_name="step01_groundwater_adjustment", run=run)


def build_step02_root_development_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 2 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "day": variables.get("day", day),
                "planting_date": variables["planting_date"],
                "DAP": variables["DAP"],
                "GDD_now": variables.get("GDD_now", 0),
                "Delayed_GDDays": variables["Delayed_GDDays"],
                "Zr": variables["Zr"],
                "Tr_ratio": variables["Tr_ratio"],
                "CCiActual": variables["CCiActual"],
                "CC_NoWaterStress": variables["CC_NoWaterStress"],
                "germination": variables["germination"],
                "SumWaBal_Tpot": variables["SumWaBal_Tpot"],
                "SumWaBal_Tact": variables["SumWaBal_Tact"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "GDD": variables["GDD"],
                "GDD_daily": variables["GDD_daily"],
                "RootMin": variables["RootMin"],
                "Pct_z_starting": variables["Pct_z_starting"],
                "half_GDDays_ToEmergence": variables["half_GDDays_ToEmergence"],
                "GDDays_ToMaxRooting": variables["GDDays_ToMaxRooting"],
                "RootMax": variables["RootMax"],
                "RootShape": variables["RootShape"],
                "Z_profile": variables["Z_profile"],
                "Soil_nLayer": variables["Soil_nLayer"],
                "fshape_root_ws": variables["fshape_root_ws"],
                "P_up_stomata": variables["P_up_stomata"],
                "KsShapeFactor_Stomata": variables["KsShapeFactor_Stomata"],
                "SxTop": variables["SxTop"],
                "SxBot": variables["SxBot"],
                "water_table": variables["water_table"],
                "z_WT": variables["z_WT"],
            },
        )
        step02_root_development.run(step_state, step_context)
        variables["GDD_now"] = step_state.values.get("GDD_now", variables.get("GDD_now", 0))
        variables["Zr"] = step_state.values["Zr"]
        variables["S_cor"] = step_state.values.get("S_cor", variables.get("S_cor", 1))
        return step_state

    return DailyStepCall(module_name="step02_root_development", run=run)


def build_step03_pre_irrigation_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 3 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "IrrMethod": variables["IrrMethod"],
                "DAP": variables["DAP"],
                "Zr": variables["Zr"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "RootMin": variables["RootMin"],
                "Z_profile": variables["Z_profile"],
                "NetIrrSMT": variables["NetIrrSMT"],
                "crop_p_up": variables["crop_p_up"],
            },
        )
        step03_pre_irrigation.run(step_state, step_context)
        variables["Compartment_WaterContent"] = step_state.values["Compartment_WaterContent"]
        variables["PreIrr_amount"] = step_state.values["PreIrr_amount"]
        variables["PreIrr"] = step_state.values.get("PreIrr", variables.get("PreIrr", False))
        return step_state

    return DailyStepCall(module_name="step03_pre_irrigation", run=run)


def build_step04_drainage_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 4 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
                "th_FC_adj": variables["th_FC_adj"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "Z_profile": variables["Z_profile"],
                "roundc_int32": variables["roundc_int32"],
            },
        )
        step04_drainage.run(step_state, step_context)
        variables["Compartment_WaterContent"] = step_state.values["Compartment_WaterContent"]
        variables["DeepPerc"] = step_state.values["DeepPerc"]
        variables["FluxOut"] = step_state.values["FluxOut"]
        variables["tau"] = step_state.values["tau"]
        outputs.values["Fluxout_sum"][day - 1] = variables["FluxOut"]
        return step_state

    return DailyStepCall(module_name="step04_drainage", run=run)


def build_step05_surface_runoff_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 5 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "FieldMngt_SRinhb": variables["FieldMngt_SRinhb"],
                "FieldMngt_Bunds": variables["FieldMngt_Bunds"],
                "Management_BundHeight": variables["Management_BundHeight"],
                "Precp": variables["Precp"],
                "day": day,
                "CN": variables["CN"],
                "Management_CNcorrection": variables["Management_CNcorrection"],
                "Soil_AdjCN": variables["Soil_AdjCN"],
                "Z_profile": variables["Z_profile"],
                "Soil_zCN": variables["Soil_zCN"],
                "Soil_nComp": variables["Soil_nComp"],
            },
        )
        step05_surface_runoff.run(step_state, step_context)
        variables["Runoff"] = step_state.values["Runoff"]
        variables["Infl"] = step_state.values["Infl"]
        variables["DaysSubmerged"] = step_state.values.get(
            "DaysSubmerged",
            variables.get("DaysSubmerged", 0),
        )
        return step_state

    return DailyStepCall(module_name="step05_surface_runoff", run=run)


def build_step06_irrigation_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 6 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "Zr": variables["Zr"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
                "GDD_now": variables["GDD_now"] if variables["growing_season"] == True else 0,
                "Delayed_GDDays": variables["Delayed_GDDays"],
                "DAP": variables["DAP"],
                "Tr_pot_irri": variables["Tr_pot_irri"],
                "EPot": variables["EPot"],
                "Runoff": variables["Runoff"],
                "IrrMethod": variables["IrrMethod"],
                "Irr_cum": variables["Irr_cum"],
            }
        )
        context_values = {
            "root_zone_WC": variables["root_zone_WC"],
            "Z_profile": variables["Z_profile"],
            "Soil_top_layer": variables["Soil_top_layer"],
            "RootMin": variables["RootMin"],
            "AnaeroPoint": variables["AnaeroPoint"],
            "Precp": variables["Precp"],
            "day": day,
            "growth_stage": variables["growth_stage"],
            "GDD_Canopy10pct": variables["GDD_Canopy10pct"],
            "GDDays_ToMaxCanopy": variables["GDDays_ToMaxCanopy"],
            "GDDays_ToSenescence": variables["GDDays_ToSenescence"],
            "Irr_efficiency": variables["Irr_efficiency"],
            "MaxIrr": variables["MaxIrr"],
            "MaxIrrSeason": variables["MaxIrrSeason"],
            "Irr_Schedule": variables["Irr_Schedule"],
        }
        for optional_name in ("SMT", "IrrInterval", "Irr_depth"):
            if optional_name in variables:
                context_values[optional_name] = variables[optional_name]
        step_context = DailyContext(day_num_year=context.day_num_year, values=context_values)
        step06_irrigation.run(step_state, step_context)
        variables["Irr"] = step_state.values["Irr"]
        variables["Irr_cum"] = step_state.values["Irr_cum"]
        variables["Depletion"] = step_state.values["Depletion"]
        variables["TAW"] = step_state.values["TAW"]
        variables["GrowthStage"] = step_state.values.get("GrowthStage", variables.get("GrowthStage", 0))
        if "rr" in step_state.values:
            variables["rr"] = step_state.values["rr"]
        return step_state

    return DailyStepCall(module_name="step06_irrigation", run=run)


def build_step07_infiltration_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 7 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "surface_storage": variables["surface_storage"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
                "Infl": variables["Infl"],
                "growing_season": variables["growing_season"],
                "Irr": variables["Irr"],
                "Runoff": variables["Runoff"],
                "DeepPerc": variables["DeepPerc"],
                "FluxOut": variables["FluxOut"],
                "tau": variables["tau"],
                "th_FC_adj": variables["th_FC_adj"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "Z_profile": variables["Z_profile"],
                "FieldMngt_Bunds": variables["FieldMngt_Bunds"],
                "Management_BundHeight": variables["Management_BundHeight"],
                "Irr_efficiency": variables["Irr_efficiency"],
                "Soil_nComp": variables["Soil_nComp"],
            },
        )
        step07_infiltration.run(step_state, step_context)
        variables["surface_storage"] = step_state.values["surface_storage"]
        variables["Compartment_WaterContent"] = step_state.values["Compartment_WaterContent"]
        variables["DeepPerc"] = step_state.values["DeepPerc"]
        variables["Infl"] = step_state.values["Infl"]
        variables["Runoff"] = step_state.values["Runoff"]
        variables["FluxOut"] = step_state.values["FluxOut"]
        outputs.values["Fluxout_sum"][day - 1] = variables["FluxOut"]
        return step_state

    return DailyStepCall(module_name="step07_infiltration", run=run)


def build_step08_capillary_rise_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 8 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "water_table": variables["water_table"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
                "CrTot": variables.get("CrTot", 0),
                "FluxOut": variables["FluxOut"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "Z_profile": variables["Z_profile"],
                "z_WT": variables["z_WT"],
                "Soil_CRa": variables["Soil_CRa"],
                "Soil_CRb": variables["Soil_CRb"],
                "CR_power_x": variables["CR_power_x"],
                "th_FC_adj": variables["th_FC_adj"],
            },
        )
        step08_capillary_rise.run(step_state, step_context)
        variables["Compartment_WaterContent"] = step_state.values["Compartment_WaterContent"]
        variables["CrTot"] = step_state.values["CrTot"]
        return step_state

    return DailyStepCall(module_name="step08_capillary_rise", run=run)


def build_step09_germination_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 9 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "germination": variables["germination"],
                "Delayed_GDDays": variables["Delayed_GDDays"],
                "DelayedDays": variables["DelayedDays"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
                "DAP": variables["DAP"],
                "Protected_Seed": variables["Protected_Seed"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "Z_profile": variables["Z_profile"],
                "RootMin": variables["RootMin"],
                "WC_Germ_Thr": variables["WC_Germ_Thr"],
                "Seedling": variables["Seedling"],
                "GDD_daily": variables["GDD_daily"],
            },
        )
        step09_germination.run(step_state, step_context)
        variables["germination"] = step_state.values["germination"]
        variables["Delayed_GDDays"] = step_state.values["Delayed_GDDays"]
        variables["DelayedDays"] = step_state.values["DelayedDays"]
        variables["Protected_Seed"] = step_state.values["Protected_Seed"]
        outputs.values["DelayedDays_sum"][day - 1] = variables["DelayedDays"]
        return step_state

    return DailyStepCall(module_name="step09_germination", run=run)


def build_step10_growth_stage_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 10 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "GDD_now": variables["GDD_now"] if variables["growing_season"] == True else 0,
                "Delayed_GDDays": variables["Delayed_GDDays"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "growth_stage": variables["growth_stage"],
                "GDD_Canopy10pct": variables["GDD_Canopy10pct"],
                "GDDays_ToMaxCanopy": variables["GDDays_ToMaxCanopy"],
                "GDDays_ToSenescence": variables["GDDays_ToSenescence"],
            },
        )
        step10_growth_stage.run(step_state, step_context)
        variables["GrowthStage"] = step_state.values["GrowthStage"]
        return step_state

    return DailyStepCall(module_name="step10_growth_stage", run=run)


def build_step11_canopy_cover_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 11 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_values = {
            "day": day,
            "growing_season": variables["growing_season"],
            "CCiActual": variables["CCiActual"],
            "CC_Adjusted": variables.get("CC_Adjusted", 0),
            "CC_NoWaterStress": variables["CC_NoWaterStress"],
            "CC_Adjusted_NoWaterStress": variables.get("CC_Adjusted_NoWaterStress", 0),
            "CCx_w_ns": variables.get("CCx_w_ns", variables.get("CCxWithered", 0)),
            "CCx_Adjusted_NoWaterStress": variables.get("CCx_Adjusted_NoWaterStress", variables.get("CC_NoWaterStress", 0)),
            "CCx_Adjusted": variables.get("CCx_Adjusted", 0),
            "CCxWithered": variables.get("CCxWithered", 0),
            "harvest_date": variables["harvest_date"],
            "CC_after_harvest": variables["CC_after_harvest"],
        }
        for name in (
            "Zr",
            "Compartment_WaterContent",
            "GDD_now",
            "Delayed_GDDays",
            "DAP",
            "No_More_Crop",
            "CCo_Adjusted",
            "Protected_Seed",
            "TimeEarlySenescence",
            "crop_dead",
            "CCx_early_sen",
            "EvapLimitON",
            "SumEToStress",
            "tmp_tCC",
        ):
            if name in variables:
                step_values[name] = variables[name]

        context_values = {
            "day": day,
            "ETo": variables["ETo"],
            "CCiActual_sum": variables["CCiActual_sum"],
        }
        for name in (
            "Z_profile",
            "Soil_top_layer",
            "RootMin",
            "AnaeroPoint",
            "root_zone_WC",
            "water_stress",
            "crop_p_up",
            "crop_p_lo",
            "f_ETadj",
            "beta",
            "fshape_w",
            "GDD_daily",
            "DaysToEmergence",
            "CCo",
            "CCx",
            "CGC",
            "GDDays_ToEmergence",
            "GDDays_ToMaxCanopy",
            "GDDays_ToSenescence",
            "GDDays_ToMaturity",
            "GDDays_FinalCCx",
            "CDC",
            "CC_development_growth",
            "CC_development_decline",
            "adjust_CCx",
            "cc_required_time",
            "LengthCanopyDecline",
            "update_CCx_CDC",
            "SumEToDelaySenescence",
            "CC_dormant",
        ):
            if name in variables:
                context_values[name] = variables[name]

        step_state = DailyState(values=step_values)
        step_context = DailyContext(day_num_year=context.day_num_year, values=context_values)
        step_outputs = DailyOutputs(
            values={
                "CGCadj_sum": outputs.values["CGCadj_sum"],
                "CCxWithered_sum": outputs.values["CCxWithered_sum"],
                "CCx_Adjusted_sum": outputs.values["CCx_Adjusted_sum"],
            }
        )
        step11_canopy_cover.run(step_state, step_context, step_outputs)
        for name in (
            "CCiActual",
            "CC_Adjusted",
            "CC_NoWaterStress",
            "CC_Adjusted_NoWaterStress",
            "CCx_w_ns",
            "CCx_Adjusted_NoWaterStress",
            "CCx_Adjusted",
            "CCxWithered",
        ):
            variables[name] = step_state.values[name]
        if variables["growing_season"] == True:
            for name in (
                "CCo_Adjusted",
                "Protected_Seed",
                "TimeEarlySenescence",
                "crop_dead",
                "CCx_early_sen",
                "EvapLimitON",
                "SumEToStress",
                "with_beta",
                "CCiPrev",
                "tmp_tCC",
            ):
                variables[name] = step_state.values[name]
        return step_state

    return DailyStepCall(module_name="step11_canopy_cover", run=run)


def build_step12_soil_evaporation_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 12 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "day": day,
                "DAP": variables["DAP"],
                "ETo_today": variables["ETo_today"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
                "surface_storage": variables["surface_storage"],
                "EvapWCsurf": variables.get("EvapWCsurf", 0),
                "Wstage2": variables.get("Wstage2", 0),
                "EvapZ": variables.get("EvapZ", variables["EvapZmin"]),
                "Evap_stage2": variables.get("Evap_stage2", True),
                "Irr": variables["Irr"],
                "IrrMethod": variables["IrrMethod"],
                "Infl": variables["Infl"],
                "CCiActual": variables["CCiActual"],
                "CC_Adjusted": variables["CC_Adjusted"],
                "CCxWithered": variables["CCxWithered"],
                "CCx_Adjusted": variables["CCx_Adjusted"],
                "EvapLimitON": variables["EvapLimitON"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "day": day,
                "Precp": variables["Precp"],
                "Kex": variables["Kex"],
                "FieldMngt_Mulch": variables["FieldMngt_Mulch"],
                "f_Mulch": variables["f_Mulch"],
                "Pct_Mulch": variables["Pct_Mulch"],
                "Wet_surf": variables["Wet_surf"],
                "REW": variables["REW"],
                "EvapZmin": variables["EvapZmin"],
                "EvapZmax": variables["EvapZmax"],
                "Evap_time_steps": variables["Evap_time_steps"],
                "Wrel_evapZ_expand": variables["Wrel_evapZ_expand"],
                "f_k_evp": variables["f_k_evp"],
                "GDD": variables["GDD"],
                "GDD_daily": variables["GDD_daily"],
                "DelayedDays": variables["DelayedDays"],
                "DaysToEmergence": variables["DaysToEmergence"],
                "DaysToMaturity": variables["DaysToMaturity"],
                "DaysToSenescence": variables["DaysToSenescence"],
                "CCEffectEvapLate": variables["CCEffectEvapLate"],
                "calculate_DAP": variables["calculate_DAP"],
                "Evap_layer_WC": variables["Evap_layer_WC"],
                "Z_profile": variables["Z_profile"],
            },
        )
        step12_soil_evaporation.run(step_state, step_context)
        for name in (
            "EAct",
            "EPot",
            "surface_storage",
            "EvapWCsurf",
            "Wstage2",
            "EvapZ",
            "Evap_stage2",
            "Compartment_WaterContent",
        ):
            variables[name] = step_state.values[name]
        return step_state

    return DailyStepCall(module_name="step12_soil_evaporation", run=run)


def build_step13_transpiration_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 13 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_values = {
            "day": day,
            "growing_season": variables["growing_season"],
            "SumWaBal_Tpot": variables["SumWaBal_Tpot"],
            "SumWaBal_Tact": variables["SumWaBal_Tact"],
            "Kctrx_NS": variables.get("Kctrx_NS", 0),
            "KsCold": variables.get("KsCold", 1),
        }
        for name in (
            "DAP",
            "CC_NoWaterStress",
            "CC_Adjusted_NoWaterStress",
            "ETo_today",
            "CCx_w_ns",
            "CCxWithered",
            "CC_Adjusted",
            "CCiActual",
            "Zr",
            "surface_storage",
            "day_submerged",
            "aer_days_comp",
            "Compartment_WaterContent",
            "with_beta",
            "TimeEarlySenescence",
            "aer_days",
            "IrrMethod",
            "IrrNet",
            "Irr_net_cum",
            "CCiPrev",
            "Tr_ratio",
            "age_days_ns",
            "Depletion",
        ):
            if name in variables:
                step_values[name] = variables[name]
        if "CCiPrev" not in step_values and "CCiActual" in variables:
            step_values["CCiPrev"] = variables["CCiActual"]

        context_values = {"day": day}
        for name in (
            "GDD",
            "GDD_daily",
            "calculate_DAP",
            "DelayedDays",
            "DaysToMaxCanopy",
            "KcTop",
            "KcDecline",
            "CO2i",
            "CO2Ref",
            "f_a_Tr",
            "DayLastCut",
            "TrColdStress",
            "GDtranspLow",
            "GDD_lo",
            "Calculate_KsCold",
            "roundc",
            "Days_aer_lag",
            "Z_profile",
            "root_zone_WC",
            "Soil_top_layer",
            "RootMin",
            "AnaeroPoint",
            "water_stress",
            "crop_p_up",
            "crop_p_lo",
            "f_ETadj",
            "beta",
            "fshape_w",
            "aeration_stress",
            "Soil_nComp",
            "SxTop",
            "SxBot",
            "S_cor",
            "NetIrrSMT",
        ):
            if name in variables:
                context_values[name] = variables[name]

        step_state = DailyState(values=step_values)
        step_context = DailyContext(day_num_year=context.day_num_year, values=context_values)
        step_outputs = DailyOutputs(values={"TrPot0_sum": outputs.values["TrPot0_sum"]})
        step13_transpiration.run(step_state, step_context, step_outputs)
        for name in (
            "TrAct",
            "TrPot0",
            "TrPot_NS",
            "IrrNet",
            "Irr_net_cum",
            "Tr_pot_irri",
            "Tr",
            "Tr_ratio",
            "SumWaBal_Tpot",
            "SumWaBal_Tact",
            "Kctrx_NS",
            "KsCold",
        ):
            variables[name] = step_state.values[name]
        if variables["growing_season"] == True:
            for name in (
                "CCiActual",
                "Compartment_WaterContent",
                "surface_storage",
                "day_submerged",
                "aer_days_comp",
                "aer_days",
                "age_days_ns",
            ):
                variables[name] = step_state.values[name]
            if "Depletion" in step_state.values:
                variables["Depletion"] = step_state.values["Depletion"]
        return step_state

    return DailyStepCall(module_name="step13_transpiration", run=run)


def build_step14_groundwater_inflow_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 14 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "wt_in_soil": variables["wt_in_soil"],
                "z_WT": variables["z_WT"],
                "Z_profile": variables["Z_profile"],
                "Soil_nComp": variables["Soil_nComp"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
            }
        )
        step14_groundwater_inflow.run(
            step_state,
            DailyContext(day_num_year=context.day_num_year),
        )
        variables["GwIn"] = step_state.values["GwIn"]
        return step_state

    return DailyStepCall(module_name="step14_groundwater_inflow", run=run)


def build_step15_reference_harvest_index_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 15 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "DAP": variables["DAP"],
                "DelayedDays": variables["DelayedDays"],
                "HIref": variables["HIref"],
                "HI_final": variables["HI_final"],
                "CCiActual": variables["CCiActual"],
                "CCxWithered": variables["CCxWithered"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "DaysToFlowering": variables["DaysToFlowering"],
                "CropType": variables["CropType"],
                "plant_Regrowth": variables["plant_Regrowth"],
                "HIo": variables["HIo"],
                "HIini": variables["HIini"],
                "tLinSwitch": variables["tLinSwitch"],
                "HIGC": variables["HIGC"],
                "dHILinear": variables["dHILinear"],
                "DaysYieldFormation": variables["DaysYieldFormation"],
                "epsilon_0": variables["epsilon_0"],
                "PercCCxHIfinal": variables["PercCCxHIfinal"],
            },
        )
        step15_reference_harvest_index.run(step_state, step_context)
        variables["HIref"] = step_state.values["HIref"]
        variables["HI_final"] = step_state.values.get("HI_final", variables["HI_final"])
        variables["YieldForm"] = step_state.values.get("YieldForm", False)
        variables["PctLagPhase"] = step_state.values.get("PctLagPhase", 0)
        return step_state

    return DailyStepCall(module_name="step15_reference_harvest_index", run=run)


def build_step16_biomass_accumulation_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 16 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "DAP": variables["DAP"],
                "DelayedDays": variables["DelayedDays"],
                "HIref": variables["HIref"],
                "PctLagPhase": variables["PctLagPhase"],
                "B": variables["B"],
                "B_NS": variables["B_NS"],
                "CC_Adjusted_NoWaterStress": variables["CC_Adjusted_NoWaterStress"],
                "Tr": variables["Tr"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "DaysToFlowering": variables["DaysToFlowering"],
                "CropType": variables["CropType"],
                "crop_determinacy": variables["crop_determinacy"],
                "GDDays_YieldFormation": variables["GDDays_YieldFormation"],
                "DaysYieldFormation": variables["DaysYieldFormation"],
                "WP": variables["WP"],
                "WPy": variables["WPy"],
                "ftype": variables["ftype"],
                "fCO2": variables["fCO2"],
                "Kctrx_NS": variables["Kctrx_NS"],
                "ETo_today": variables["ETo_today"],
                "KsCold": variables["KsCold"],
            },
        )
        step16_biomass_accumulation.run(step_state, step_context)
        variables["B"] = step_state.values["B"]
        variables["B_NS"] = step_state.values["B_NS"]
        variables["WPadj"] = step_state.values.get(
            "WPadj",
            variables.get("WPadj", variables["WP"]),
        )
        variables["dB"] = step_state.values.get("dB", variables.get("dB", 0))
        variables["dB_NS"] = step_state.values.get("dB_NS", variables.get("dB_NS", 0))
        return step_state

    return DailyStepCall(module_name="step16_biomass_accumulation", run=run)


def build_step17_harvest_index_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare Daily Step 17 and write updated variables back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "harvest_index": variables["harvest_index"],
                "harvest_index_adj": variables["harvest_index_adj"],
                "Pre_Adj": variables["Pre_Adj"],
                "HIref": variables["HIref"],
                "DAP": variables["DAP"],
                "DelayedDays": variables["DelayedDays"],
                "YieldForm": variables["YieldForm"],
                "f_pre": variables["f_pre"],
                "f_post": variables["f_post"],
                "f_pol": variables["f_pol"],
                "ScorAT1": variables["ScorAT1"],
                "ScorAT2": variables["ScorAT2"],
                "fpost_upp": variables["fpost_upp"],
                "fpost_dwn": variables["fpost_dwn"],
                "CCiActual": variables["CCiActual"],
                "B": variables["B"],
                "B_NS": variables["B_NS"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
                "TimeEarlySenescence": variables["TimeEarlySenescence"],
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "Tmin": variables["Tmin"],
                "Tmax": variables["Tmax"],
                "day": day,
                "root_zone_WC": variables["root_zone_WC"],
                "Z_profile": variables["Z_profile"],
                "Zr": variables["Zr"],
                "Soil_top_layer": variables["Soil_top_layer"],
                "RootMin": variables["RootMin"],
                "AnaeroPoint": variables["AnaeroPoint"],
                "crop_p_up": variables["crop_p_up"],
                "crop_p_lo": variables["crop_p_lo"],
                "f_ETadj": variables["f_ETadj"],
                "beta": variables["beta"],
                "fshape_w": variables["fshape_w"],
                "ETo_today": variables["ETo_today"],
                "water_stress": variables["water_stress"],
                "temperature_stress": variables["temperature_stress"],
                "CropTcold": variables["CropTcold"],
                "CropTheat": variables["CropTheat"],
                "PollinationTempRange": variables["PollinationTempRange"],
                "DaysToFlowering": variables["DaysToFlowering"],
                "CropType": variables["CropType"],
                "dHI_anthe": variables["dHI_anthe"],
                "HIadj_pre_anthe": variables["HIadj_pre_anthe"],
                "DaysLengthFlowering": variables["DaysLengthFlowering"],
                "PercCCxHIfinal": variables["PercCCxHIfinal"],
                "fExcess": variables["fExcess"],
                "HIadj_pol": variables["HIadj_pol"],
                "HIo": variables["HIo"],
                "HIadj_post_anthe": variables["HIadj_post_anthe"],
                "DaysToSenescence": variables["DaysToSenescence"],
                "crop_determinacy": variables["crop_determinacy"],
                "HI_aCoeff": variables["HI_aCoeff"],
                "HI_bCoeff": variables["HI_bCoeff"],
                "DaysYieldFormation": variables["DaysYieldFormation"],
                "DHImax": variables["DHImax"],
            },
        )
        step17_harvest_index.run(step_state, step_context)
        variables["harvest_index"] = step_state.values["harvest_index"]
        variables["harvest_index_adj"] = step_state.values["harvest_index_adj"]
        for name in (
            "Pre_Adj",
            "f_pre",
            "f_post",
            "f_pol",
            "ScorAT1",
            "ScorAT2",
            "fpost_upp",
            "fpost_dwn",
        ):
            variables[name] = step_state.values.get(name, variables[name])
        return step_state

    return DailyStepCall(module_name="step17_harvest_index", run=run)


def build_finalize_day_call(
    variables: MutableMapping[str, Any],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
) -> DailyStepCall:
    """Prepare final daily output storage and write updates back to ``variables``."""

    def run() -> DailyState:
        step_state = DailyState(
            values={
                "growing_season": variables["growing_season"],
                "B": variables["B"],
                "harvest_index_adj": variables["harvest_index_adj"],
                "GDD_now": variables["GDD_now"],
                "crop_mature": variables["crop_mature"],
                "Zr": variables["Zr"],
                "Compartment_WaterContent": variables["Compartment_WaterContent"],
                "IrrNet": variables["IrrNet"],
                "PreIrr_amount": variables["PreIrr_amount"],
                "Irr_net_cum": variables["Irr_net_cum"],
                "IrrMethod": variables["IrrMethod"],
                "Irr": variables["Irr"],
                "Irr_cum": variables["Irr_cum"],
                "DAP": variables["DAP"],
                "DelayedDays": variables["DelayedDays"],
                "DaysToEmergence": variables["DaysToEmergence"],
                "CCiActual": variables["CCiActual"],
                "No_More_Crop": variables["No_More_Crop"],
                "Tr": variables["Tr"],
                "EAct": variables["EAct"],
                "CC_NoWaterStress": variables["CC_NoWaterStress"],
                "TimeEarlySenescence": variables["TimeEarlySenescence"],
                "Tr_ratio": variables["Tr_ratio"],
                "Yield": variables["Yield"],
                "Wr": variables.get("Wr", 0),
                "water_root_depletion_Zt": variables.get("water_root_depletion_Zt", 0),
                "water_root_depletion_Rz": variables.get("water_root_depletion_Rz", 0),
                "TAW_Zt": variables.get("TAW_Zt", 0),
                "TAW_Rz": variables.get("TAW_Rz", 0),
                "IrrDay": variables.get("IrrDay", 0),
                "IrrTot": variables.get("IrrTot", 0),
                "Depletion": variables.get("Depletion", 0),
                "taw": variables.get("taw", 0),
            }
        )
        step_context = DailyContext(
            day_num_year=context.day_num_year,
            values={
                "day": day,
                "Fert_stress_GGCMI": variables["Fert_stress_GGCMI"],
                "GDDays_ToMaturity": variables["GDDays_ToMaturity"],
                "root_zone_WC": variables["root_zone_WC"],
                "Z_profile": variables["Z_profile"],
                "Soil_top_layer": variables["Soil_top_layer"],
                "RootMin": variables["RootMin"],
                "AnaeroPoint": variables["AnaeroPoint"],
                "roundc": variables["roundc"],
            },
        )
        step_outputs = DailyOutputs(
            values={
                "CCiActual_sum": outputs.values["CCiActual_sum"],
                "B_sum": outputs.values["B_sum"],
                "HI_sum": outputs.values["HI_sum"],
                "Yield_sum": outputs.values["Yield_sum"],
                "Zr_sum": outputs.values["Zr_sum"],
                "Tr_sum": outputs.values["Tr_sum"],
                "Compartment_WaterContent_sum": outputs.values["Compartment_WaterContent_sum"],
                "EvaP_sum": outputs.values["EvaP_sum"],
                "CC_NoWaterStress_sum": outputs.values["CC_NoWaterStress_sum"],
                "TimeEarlySenescence_sum": outputs.values["TimeEarlySenescence_sum"],
                "Tr_ratio_sum": outputs.values["Tr_ratio_sum"],
                "Wr_sum": outputs.values["Wr_sum"],
            }
        )
        finalize_day.run(step_state, step_context, step_outputs)
        for name in (
            "Yield",
            "crop_mature",
            "Wr",
            "water_root_depletion_Zt",
            "water_root_depletion_Rz",
            "TAW_Zt",
            "TAW_Rz",
            "IrrNet",
            "Irr_net_cum",
            "IrrDay",
            "IrrTot",
            "Depletion",
            "taw",
            "No_More_Crop",
        ):
            variables[name] = step_state.values[name]
        return step_state

    return DailyStepCall(module_name="finalize_day", run=run)
