import importlib
from pathlib import Path
import unittest


STEP_MODULES = [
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


class DailyStructureTest(unittest.TestCase):
    def test_all_daily_step_modules_export_run(self):
        for module_name in STEP_MODULES:
            module = importlib.import_module(f"aquacrop_pipeline.daily.{module_name}")
            self.assertTrue(callable(module.run), module_name)

    def test_orchestrator_declares_daily_steps_in_order(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        source = simulation.DAILY_STEP_MODULES
        self.assertEqual(source, STEP_MODULES)

    def test_orchestrator_exposes_each_step_runner(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        self.assertEqual(list(simulation.DAILY_STEP_RUNNERS), simulation.DAILY_PIPELINE_MODULES)
        for module_name, runner in simulation.DAILY_STEP_RUNNERS.items():
            self.assertTrue(callable(runner), module_name)

    def test_orchestrator_declares_full_daily_pipeline_in_order(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        self.assertEqual(simulation.DAILY_PIPELINE_MODULES, [*STEP_MODULES, "finalize_day"])

    def test_orchestrator_runs_prepared_step_calls_in_order(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        calls = []

        prepared_calls = [
            simulation.DailyStepCall(module_name=name, run=lambda name=name: calls.append(name))
            for name in simulation.DAILY_PIPELINE_MODULES
        ]

        simulation.run_daily_step_sequence(prepared_calls)

        self.assertEqual(calls, simulation.DAILY_PIPELINE_MODULES)

    def test_orchestrator_rejects_out_of_order_step_calls(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        prepared_calls = [
            simulation.DailyStepCall(module_name=name, run=lambda: None)
            for name in reversed(simulation.DAILY_PIPELINE_MODULES)
        ]

        with self.assertRaises(ValueError):
            simulation.run_daily_step_sequence(prepared_calls)

    def test_daily_simulation_runs_factory_for_each_day(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        state_module = importlib.import_module("aquacrop_pipeline.daily.state")
        context_module = importlib.import_module("aquacrop_pipeline.daily.context")
        outputs_module = importlib.import_module("aquacrop_pipeline.daily.outputs")
        calls = []

        def factory(day, state, context, outputs):
            return [
                simulation.DailyStepCall(
                    module_name=name,
                    run=lambda day=day, name=name: calls.append((day, name)),
                )
                for name in simulation.DAILY_PIPELINE_MODULES
            ]

        state = state_module.DailyState()
        context = context_module.DailyContext(day_num_year=2)
        outputs = outputs_module.DailyOutputs()

        result = simulation.run_daily_simulation(state, context, outputs, step_call_factory=factory)

        self.assertIs(result, outputs)
        self.assertEqual(state.day, 2)
        self.assertEqual(len(calls), 2 * len(simulation.DAILY_PIPELINE_MODULES))
        self.assertEqual(calls[0], (1, simulation.DAILY_PIPELINE_MODULES[0]))
        self.assertEqual(calls[-1], (2, simulation.DAILY_PIPELINE_MODULES[-1]))

    def test_make_daily_step_calls_orders_bridge_builders_by_pipeline(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        state_module = importlib.import_module("aquacrop_pipeline.daily.state")
        context_module = importlib.import_module("aquacrop_pipeline.daily.context")
        outputs_module = importlib.import_module("aquacrop_pipeline.daily.outputs")
        calls = []

        bridge_builders = {
            name: (
                lambda day, state, context, outputs, name=name: simulation.DailyStepCall(
                    module_name=name,
                    run=lambda name=name: calls.append(name),
                )
            )
            for name in reversed(simulation.DAILY_PIPELINE_MODULES)
        }

        prepared_calls = simulation.make_daily_step_calls(
            bridge_builders,
            day=1,
            state=state_module.DailyState(),
            context=context_module.DailyContext(day_num_year=1),
            outputs=outputs_module.DailyOutputs(),
        )
        simulation.run_daily_step_sequence(prepared_calls)

        self.assertEqual(calls, simulation.DAILY_PIPELINE_MODULES)

    def test_make_daily_step_calls_rejects_missing_bridge_builder(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        state_module = importlib.import_module("aquacrop_pipeline.daily.state")
        context_module = importlib.import_module("aquacrop_pipeline.daily.context")
        outputs_module = importlib.import_module("aquacrop_pipeline.daily.outputs")

        with self.assertRaises(KeyError):
            simulation.make_daily_step_calls(
                {},
                day=1,
                state=state_module.DailyState(),
                context=context_module.DailyContext(day_num_year=1),
                outputs=outputs_module.DailyOutputs(),
            )

    def test_daily_simulation_accepts_bridge_builder_mapping(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        state_module = importlib.import_module("aquacrop_pipeline.daily.state")
        context_module = importlib.import_module("aquacrop_pipeline.daily.context")
        outputs_module = importlib.import_module("aquacrop_pipeline.daily.outputs")
        calls = []

        bridge_builders = {
            name: (
                lambda day, state, context, outputs, name=name: simulation.DailyStepCall(
                    module_name=name,
                    run=lambda day=day, name=name: calls.append((day, name)),
                )
            )
            for name in simulation.DAILY_PIPELINE_MODULES
        }

        simulation.run_daily_simulation(
            state_module.DailyState(),
            context_module.DailyContext(day_num_year=2),
            outputs_module.DailyOutputs(),
            bridge_builders=bridge_builders,
        )

        self.assertEqual(len(calls), 2 * len(simulation.DAILY_PIPELINE_MODULES))
        self.assertEqual(calls[0], (1, simulation.DAILY_PIPELINE_MODULES[0]))
        self.assertEqual(calls[-1], (2, simulation.DAILY_PIPELINE_MODULES[-1]))

    def test_default_daily_bridge_builders_cover_full_pipeline(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")

        bridge_builders = simulation.get_default_daily_bridge_builders()

        self.assertEqual(list(bridge_builders), simulation.DAILY_PIPELINE_MODULES)
        for module_name, builder in bridge_builders.items():
            self.assertTrue(callable(builder), module_name)

    def test_daily_simulation_uses_default_bridge_builders(self):
        simulation = importlib.import_module("aquacrop_pipeline.daily.simulation")
        state_module = importlib.import_module("aquacrop_pipeline.daily.state")
        context_module = importlib.import_module("aquacrop_pipeline.daily.context")
        outputs_module = importlib.import_module("aquacrop_pipeline.daily.outputs")
        calls = []

        def fake_default_builders():
            return {
                name: (
                    lambda day, state, context, outputs, name=name: simulation.DailyStepCall(
                        module_name=name,
                        run=lambda day=day, name=name: calls.append((day, name)),
                    )
                )
                for name in simulation.DAILY_PIPELINE_MODULES
            }

        original = simulation.get_default_daily_bridge_builders
        simulation.get_default_daily_bridge_builders = fake_default_builders
        try:
            simulation.run_daily_simulation(
                state_module.DailyState(),
                context_module.DailyContext(day_num_year=1),
                outputs_module.DailyOutputs(),
            )
        finally:
            simulation.get_default_daily_bridge_builders = original

        self.assertEqual(calls, [(1, name) for name in simulation.DAILY_PIPELINE_MODULES])

    def test_simulation_model_daily_loop_uses_orchestrator(self):
        source_path = Path(__file__).resolve().parents[1] / "aquacrop_pipeline" / "simulation_model.py"
        source = source_path.read_text(encoding="utf-8", errors="replace")

        self.assertIn("get_default_daily_bridge_builders", source)
        self.assertIn("make_daily_step_calls", source)
        self.assertIn("run_daily_step_sequence", source)
        self.assertIn("daily_bridge_builders", source)

    def test_simulation_model_daily_loop_removed_dead_step_block(self):
        source_path = Path(__file__).resolve().parents[1] / "aquacrop_pipeline" / "simulation_model.py"
        source = source_path.read_text(encoding="utf-8", errors="replace")

        self.assertNotIn("step01_groundwater_adjustment.run(step01_state", source)
        self.assertNotIn("step17_harvest_index.run(step17_state", source)
        self.assertNotIn("finalize_day.run(finalize_state", source)


if __name__ == "__main__":
    unittest.main()
