import argparse
import yaml 
import pandas as pd
from pathlib import Path

from config import aquacrop_input_config as input_config
from aquacrop_pipeline import run_aquacrop_simulation
from aquacrop_pipeline.inputs import load_crop_parameters, load_fertility_rates
from aquacrop_pipeline.outputs import build_final_yield_dataframe
from aquacrop_pipeline.simulation_inputs import get_location_crop_calendar, get_location_fertility_rate, get_location_soil_inputs

parser = argparse.ArgumentParser()
parser.add_argument("--config", required = True)
parser.add_argument("--model", required = True)
parser.add_argument("--scenario", required = True)
parser.add_argument("--chunk", required = True, help = "Text file: one location_index per line")
parser.add_argument("--management", required = True, choices = ["rainfed", "irrigated"])
arguments = parser.parse_args()

config = yaml.safe_load(open(arguments.config))
model = arguments.model 
scenario = arguments.scenario
management = arguments.management 

irrigation_method = 0 if management == "rainfed" else 4
co2_file_name = config["co2_file"][scenario]
start_year, end_year = config["sim_years"][scenario]
simulation_years = list(range(start_year, end_year + 1))

working_directory = Path(config["working_root"]) / f"{model}_{scenario}"
climate_start_year = int((working_directory / "climate_start_year.txt").read_text().strip())

########################
# READ CHUNK LIST
########################
location_ids = [line.strip() for line in open(arguments.chunk) if line.strip()]
chunk_name = Path(arguments.chunk).stem

########################
# OUTPUT FOLDER
########################
yield_output_directory = working_directory / "yields"
yield_output_directory.mkdir(parents = True, exist_ok = True)

############################
# LOAD INPUTS
############################
pipeline_paths = input_config.INPUT_PATHS
crop_parameters = load_crop_parameters(pipeline_paths, crop_file_name = input_config.CROP_FILE_NAME)

fertility_enabled = False     # the fertilizer lookup needs county codes, not grid cells
fertility_rates = load_fertility_rates(pipeline_paths) if fertility_enabled else None

yield_tables = []
for cell_num, loc_id in enumerate(location_ids):
    if cell_num % 50 == 0:
        print(f"Cell {cell_num} / {len(location_ids)}")
    try:
        soil_inputs = get_location_soil_inputs(loc_id, soil_csv = input_config.SOIL_INPUT_CSV)
        planting_date, harvest_date = get_location_crop_calendar(loc_id, crop_calendar_csv = input_config.CROP_CALENDAR_CSV,
                                                                 planting_date = None, harvest_date = None)

        if fertility_rates is None:
            fertility_rate = None
        else:
            fertility_rate = get_location_fertility_rate(loc_id, explicit_rate = None, fert_rates = fertility_rates)

        yearly_yields = run_aquacrop_simulation(
            location_index = loc_id,
            irrigation_method = irrigation_method,
            start_year = start_year,
            end_year = end_year,
            planting_date = planting_date,
            harvest_date = harvest_date,
            sand_perc = soil_inputs["sand_perc"],
            clay_perc = soil_inputs["clay_perc"],
            silt_perc = soil_inputs["silt_perc"],
            soil_depth_bounds = soil_inputs.get("soil_depth_bounds"),
            Fert_rate = fertility_rate,
            Fert_or_not = fertility_enabled,
            input_config = input_config,
            crop_para = crop_parameters,
            parameter_mode = input_config.PARAMETER_MODE,
            customized_parameters = input_config.CUSTOMIZED_PARAMETERS,
            climate_start_year = climate_start_year,
            co2_file_name = co2_file_name
        )

        yield_tables.append(build_final_yield_dataframe(loc_id, simulation_years, yearly_yields))

    except Exception as error:
        print(f"Cell {loc_id} FAILED: {error}")


if yield_tables:
    all_yields = pd.concat(yield_tables, ignore_index = True)
else:
    all_yields = pd.DataFrame(columns = ["location_index", "year", "yield"])

output_file = yield_output_directory / f"yield_{management}_{chunk_name}.csv"
all_yields.to_csv(output_file, index = False)
