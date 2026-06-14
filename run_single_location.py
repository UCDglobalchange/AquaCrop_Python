"""Run one AquaCrop simulation from the project root."""

from config import aquacrop_input_config as input_config

from aquacrop_pipeline import run_aquacrop_simulation
from aquacrop_pipeline.inputs import load_crop_parameters
from aquacrop_pipeline.inputs import load_fertility_rates
from aquacrop_pipeline.outputs import build_final_yield_dataframe
from aquacrop_pipeline.simulation_inputs import get_location_crop_calendar
from aquacrop_pipeline.simulation_inputs import get_location_fertility_rate
from aquacrop_pipeline.simulation_inputs import get_location_irrigation_method
from aquacrop_pipeline.simulation_inputs import get_location_soil_inputs


LOCATION_INDEX = "17075"
START_YEAR = 2000
END_YEAR = 2024
PLANTING_DATE = None
HARVEST_DATE = None


def resolve_fertility_rate(paths):
    management = input_config.MANAGEMENT_CONFIG
    if not management["fert_or_not"]:
        return None
    if management["fertility_rate"] is not None:
        return management["fertility_rate"]

    fert_rates = load_fertility_rates(paths)
    return get_location_fertility_rate(
        LOCATION_INDEX,
        explicit_rate=None,
        fert_rates=fert_rates,
    )


def resolve_irrigation_method():
    management = input_config.MANAGEMENT_CONFIG
    return get_location_irrigation_method(
        LOCATION_INDEX,
        irrigation_method_csv=input_config.IRRIGATION_METHOD_CSV,
        irrigation_method=management["irrigation_method"],
    )


def main():
    paths = input_config.INPUT_PATHS
    crop_para = load_crop_parameters(paths, crop_file_name=input_config.CROP_FILE_NAME)
    soil_inputs = get_location_soil_inputs(LOCATION_INDEX, soil_csv=input_config.SOIL_INPUT_CSV)
    planting_date, harvest_date = get_location_crop_calendar(
        LOCATION_INDEX,
        crop_calendar_csv=input_config.CROP_CALENDAR_CSV,
        planting_date=PLANTING_DATE,
        harvest_date=HARVEST_DATE,
    )

    yearly_yield = run_aquacrop_simulation(
        location_index=LOCATION_INDEX,
        irrigation_method=resolve_irrigation_method(),
        start_year=START_YEAR,
        end_year=END_YEAR,
        planting_date=planting_date,
        harvest_date=harvest_date,
        sand_perc=soil_inputs["sand_perc"],
        clay_perc=soil_inputs["clay_perc"],
        silt_perc=soil_inputs["silt_perc"],
        soil_depth_bounds=soil_inputs.get("soil_depth_bounds"),
        Fert_rate=resolve_fertility_rate(paths),
        Fert_or_not=input_config.MANAGEMENT_CONFIG["fert_or_not"],
        input_config=input_config,
        crop_para=crop_para,
        parameter_mode=input_config.PARAMETER_MODE,
        customized_parameters=input_config.CUSTOMIZED_PARAMETERS,
        climate_start_year=input_config.CLIMATE_START_YEAR,
        co2_file_name=input_config.CO2_FILE_NAME,
    )

    years = list(range(START_YEAR, END_YEAR + 1))
    output = build_final_yield_dataframe(LOCATION_INDEX, years, yearly_yield)
    input_config.OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    output.to_csv(input_config.FINAL_YIELD_CSV, index=False)
    print(output.to_string(index=False))


if __name__ == "__main__":
    main()
