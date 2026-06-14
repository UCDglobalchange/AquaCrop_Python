import inspect
import unittest


class SimulationModelEntrypointTest(unittest.TestCase):
    def test_imports_without_spotpy_and_exposes_run_function(self):
        from aquacrop_pipeline import run_aquacrop_simulation
        from aquacrop_pipeline import simulation_model

        self.assertFalse(hasattr(simulation_model, "spotpy"))
        self.assertTrue(callable(simulation_model.run_aquacrop_simulation))
        self.assertIs(run_aquacrop_simulation, simulation_model.run_aquacrop_simulation)

        signature = inspect.signature(simulation_model.run_aquacrop_simulation)
        for name in (
            "location_index",
            "irrigation_method",
            "start_year",
            "end_year",
            "planting_date",
            "harvest_date",
            "sand_perc",
            "clay_perc",
            "silt_perc",
            "soil_depth_bounds",
            "Fert_rate",
            "Fert_or_not",
            "input_config",
            "input_paths",
            "crop_para",
            "parameter_mode",
            "customized_parameters",
            "climate_start_year",
            "co2_file_name",
        ):
            self.assertIn(name, signature.parameters)


if __name__ == "__main__":
    unittest.main()
