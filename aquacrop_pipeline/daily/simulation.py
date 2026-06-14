"""Orchestrator for AquaCrop daily simulation steps.

This module owns the daily pipeline order. Step-specific bridge code can prepare
the inputs each module needs, then hand those prepared calls to the orchestrator
for ordered execution.
"""

from collections.abc import Callable, Iterable, Mapping, MutableMapping
from dataclasses import dataclass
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
from .state import DailyState


DAILY_STEP_MODULES = [
    "step01_groundwater_adjustment",
    "step02_root_development",
    "step03_pre_irrigation",
    "step04_drainage",
    "step05_surface_runoff",
    "step06_irrigation",
    "step07_infiltration",
    "step08_capillary_rise",
    "step09_germination",
    "step10_growth_stage",
    "step11_canopy_cover",
    "step12_soil_evaporation",
    "step13_transpiration",
    "step14_groundwater_inflow",
    "step15_reference_harvest_index",
    "step16_biomass_accumulation",
    "step17_harvest_index",
]

DAILY_PIPELINE_MODULES = [*DAILY_STEP_MODULES, "finalize_day"]

DAILY_STEP_RUNNERS = {
    "step01_groundwater_adjustment": step01_groundwater_adjustment.run,
    "step02_root_development": step02_root_development.run,
    "step03_pre_irrigation": step03_pre_irrigation.run,
    "step04_drainage": step04_drainage.run,
    "step05_surface_runoff": step05_surface_runoff.run,
    "step06_irrigation": step06_irrigation.run,
    "step07_infiltration": step07_infiltration.run,
    "step08_capillary_rise": step08_capillary_rise.run,
    "step09_germination": step09_germination.run,
    "step10_growth_stage": step10_growth_stage.run,
    "step11_canopy_cover": step11_canopy_cover.run,
    "step12_soil_evaporation": step12_soil_evaporation.run,
    "step13_transpiration": step13_transpiration.run,
    "step14_groundwater_inflow": step14_groundwater_inflow.run,
    "step15_reference_harvest_index": step15_reference_harvest_index.run,
    "step16_biomass_accumulation": step16_biomass_accumulation.run,
    "step17_harvest_index": step17_harvest_index.run,
    "finalize_day": finalize_day.run,
}


@dataclass(frozen=True)
class DailyStepCall:
    """A prepared daily step invocation.

    ``module_name`` must match ``DAILY_PIPELINE_MODULES``. ``run`` is usually a
    small closure that builds the step-specific state/context bridge, calls the
    module, and writes updated values back to the local model scope.
    """

    module_name: str
    run: Callable[[], Any]


def get_daily_pipeline_order(include_finalize: bool = True) -> list[str]:
    """Return the AquaCrop daily module order."""
    if include_finalize:
        return list(DAILY_PIPELINE_MODULES)
    return list(DAILY_STEP_MODULES)


def validate_daily_step_sequence(
    step_calls: Iterable[DailyStepCall],
    expected_order: list[str] | None = None,
) -> list[DailyStepCall]:
    """Validate that prepared calls match the declared daily pipeline order."""
    calls = list(step_calls)
    expected = DAILY_PIPELINE_MODULES if expected_order is None else expected_order
    actual = [call.module_name for call in calls]
    if actual != expected:
        raise ValueError(f"Daily step order mismatch. Expected {expected}, got {actual}.")
    return calls


def run_daily_step_sequence(
    step_calls: Iterable[DailyStepCall],
    expected_order: list[str] | None = None,
) -> list[Any]:
    """Run prepared daily step calls in AquaCrop model order."""
    calls = validate_daily_step_sequence(step_calls, expected_order=expected_order)
    return [call.run() for call in calls]


BridgeBuilder = Callable[[int, DailyState, DailyContext, DailyOutputs], DailyStepCall]


def get_default_daily_bridge_builders(
    variables: MutableMapping[str, Any] | None = None,
) -> dict[str, BridgeBuilder]:
    """Return bridge builders for the full daily pipeline.

    By default each builder uses ``state.values`` as the shared variable table.
    Passing ``variables`` lets callers bind the builders to an existing mapping.
    """
    from . import bridge_builders as builders

    raw_builders = {
        "step01_groundwater_adjustment": builders.build_step01_groundwater_adjustment_call,
        "step02_root_development": builders.build_step02_root_development_call,
        "step03_pre_irrigation": builders.build_step03_pre_irrigation_call,
        "step04_drainage": builders.build_step04_drainage_call,
        "step05_surface_runoff": builders.build_step05_surface_runoff_call,
        "step06_irrigation": builders.build_step06_irrigation_call,
        "step07_infiltration": builders.build_step07_infiltration_call,
        "step08_capillary_rise": builders.build_step08_capillary_rise_call,
        "step09_germination": builders.build_step09_germination_call,
        "step10_growth_stage": builders.build_step10_growth_stage_call,
        "step11_canopy_cover": builders.build_step11_canopy_cover_call,
        "step12_soil_evaporation": builders.build_step12_soil_evaporation_call,
        "step13_transpiration": builders.build_step13_transpiration_call,
        "step14_groundwater_inflow": builders.build_step14_groundwater_inflow_call,
        "step15_reference_harvest_index": builders.build_step15_reference_harvest_index_call,
        "step16_biomass_accumulation": builders.build_step16_biomass_accumulation_call,
        "step17_harvest_index": builders.build_step17_harvest_index_call,
        "finalize_day": builders.build_finalize_day_call,
    }

    def bind_builder(raw_builder: Callable[..., DailyStepCall]) -> BridgeBuilder:
        def build(day: int, state: DailyState, context: DailyContext, outputs: DailyOutputs) -> DailyStepCall:
            shared_variables = state.values if variables is None else variables
            return raw_builder(shared_variables, day, state, context, outputs)

        return build

    return {name: bind_builder(raw_builders[name]) for name in DAILY_PIPELINE_MODULES}


def make_daily_step_calls(
    bridge_builders: Mapping[str, BridgeBuilder],
    day: int,
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs,
    expected_order: list[str] | None = None,
) -> list[DailyStepCall]:
    """Build prepared daily step calls in AquaCrop pipeline order."""
    order = DAILY_PIPELINE_MODULES if expected_order is None else expected_order
    missing = [name for name in order if name not in bridge_builders]
    if missing:
        raise KeyError(f"Missing daily bridge builder(s): {missing}")

    calls = [
        bridge_builders[module_name](day, state, context, outputs)
        for module_name in order
    ]
    return validate_daily_step_sequence(calls, expected_order=order)


def run_daily_simulation(
    state: DailyState,
    context: DailyContext,
    outputs: DailyOutputs | None = None,
    step_call_factory: Callable[[int, DailyState, DailyContext, DailyOutputs], Iterable[DailyStepCall]] | None = None,
    bridge_builders: Mapping[str, BridgeBuilder] | None = None,
) -> DailyOutputs:
    """Run the daily simulation using a caller-provided bridge factory.

    The current refactor keeps step-specific bridge code close to the original
    model until the broader model state is formalized. A factory makes that
    explicit: for each day it prepares calls in ``DAILY_PIPELINE_MODULES`` order,
    and this orchestrator validates and executes them.
    """
    if outputs is None:
        outputs = DailyOutputs()
    if step_call_factory is None and bridge_builders is None:
        bridge_builders = get_default_daily_bridge_builders()

    if step_call_factory is None and bridge_builders is not None:
        step_call_factory = lambda day, state, context, outputs: make_daily_step_calls(
            bridge_builders,
            day=day,
            state=state,
            context=context,
            outputs=outputs,
        )

    for day in range(1, context.day_num_year + 1):
        state.day = day
        prepared_calls = step_call_factory(day, state, context, outputs)
        run_daily_step_sequence(prepared_calls)

    outputs.values["final_state"] = state
    return outputs
