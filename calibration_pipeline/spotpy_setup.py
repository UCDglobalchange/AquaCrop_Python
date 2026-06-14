"""SpotPy glue for the AquaCrop calibration extension."""

from .failure_logging import append_failure_log
from .objective import location_mean_nrmse
from .objective import objective_value
from .runner import parameter_vector_to_calibrated_crop_para
from .runner import run_parameter_set


def install_spotpy_uniform_parameters(setup_class, calibration_specs):
    """Attach SpotPy Uniform parameters to a setup class in calibration-spec order."""
    try:
        from spotpy.parameter import Uniform
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError("spotpy is required to run SpotPy calibration") from exc

    for spec in calibration_specs:
        setattr(
            setup_class,
            spec["par"],
            Uniform(low=spec["low"], high=spec["high"], optguess=spec["default"]),
        )


class SpotPyAquaCropSetup:
    """SpotPy setup wrapper around the AquaCrop-only simulation pipeline."""

    def __init__(
        self,
        *,
        calibration_specs,
        simulation_jobs,
        observed_yield,
        crop_para,
        input_paths,
        input_config=None,
        drop_first_simulation_year=True,
        climate_start_year=None,
        co2_file_name=None,
        penalty_value=1e9,
        simulation_function=None,
        objective_function=location_mean_nrmse,
        failure_log_path=None,
    ):
        self.calibration_specs = calibration_specs
        self.simulation_jobs = simulation_jobs
        self.observed_yield = observed_yield
        self.crop_para = crop_para
        self.input_paths = input_paths
        self.input_config = input_config
        self.drop_first_simulation_year = drop_first_simulation_year
        self.climate_start_year = climate_start_year
        self.co2_file_name = co2_file_name
        self.penalty_value = float(penalty_value)
        self.simulation_function = simulation_function
        self.objective_function = objective_function
        self.failure_log_path = failure_log_path

    def simulation(self, x):
        try:
            calibrated_crop_para = parameter_vector_to_calibrated_crop_para(x, self.calibration_specs, self.crop_para)
            kwargs = {
                "crop_para": calibrated_crop_para,
                "input_paths": self.input_paths,
                "input_config": self.input_config,
                "drop_first_simulation_year": self.drop_first_simulation_year,
                "climate_start_year": self.climate_start_year,
                "co2_file_name": self.co2_file_name,
            }
            if self.simulation_function is not None:
                kwargs["simulation_function"] = self.simulation_function
            simulated = run_parameter_set(self.simulation_jobs, **kwargs)
            return simulated["simulated_yield"].tolist()
        except Exception as error:
            if self.failure_log_path is not None:
                append_failure_log(self.failure_log_path, parameter_vector=x, error=error)
            return [self.penalty_value] * len(self.observed_yield)

    def evaluation(self):
        return self.observed_yield["observed_yield"].astype(float).tolist()

    def objectivefunction(self, simulation, evaluation, params=None):
        simulated = self.observed_yield[["location_index", "year"]].copy()
        simulated["simulated_yield"] = simulation
        return objective_value(self.objective_function(self.observed_yield, simulated))
