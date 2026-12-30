import yaml 
import pandas as pd
from pathlib import Path
import argparse 
import aquacrop_patches
from aquacrop_pipeline import run_aquacrop_simulation
from aquacrop_pipeline.inputs import AquaCropInputPaths, load_crop_parameters
from aquacrop_pipeline.simulation_inputs import get_location_soil_inputs

##################
# PARSER
##################
parser = argparse.ArgumentParser()
parser.add_argument("--config", required = True)
parser.add_argument("--scenario", required = True)
parser.add_argument("--member", required = True)
parser.add_argument("--parameters", required = True)
parser.add_argument("--calendar", required = True)
parser.add_argument("--chunk", required = True, help = "text file with location index")
parser.add_argument("--management", required = True, choices = ["rainfed", "irrigated"])
arguments = parser.parse_args()

with open(arguments.config) as config_file:
    config = yaml.safe_load(config_file)
scenario = arguments.scenario
member = arguments.member
parameters = arguments.parameters
calendar = arguments.calendar
management = arguments.management

#0 = no irrigation, 4 = soil refilled every day so it is at field capac.
irrigation_method = 0 if management == "rainfed" else 4

#Spin up years included in simulation and extra year at end for AquaCrop
first_year, last_year = config["scenarios"][scenario]["years"]
start_year = first_year - config["spinup_years"]
simulation_years = list(range(start_year, last_year + 1))
working_directory = Path(config["working_root"]) / scenario / member

########################
# READ CHUNK LIST
########################
location_ids = [line.strip() for line in open(arguments.chunk) if line.strip()]
chunk_name = Path(arguments.chunk).stem

########################
# OUTPUT FILE
########################
yield_output_directory = working_directory / f"yields_{parameters}_{calendar}"
yield_output_directory.mkdir(parents = True, exist_ok = True)
output_file = yield_output_directory / f"{management}_{chunk_name}.csv"

if output_file.exists():
    print(f"{output_file.name} is already done")
    raise SystemExit

############################
# LOAD INPUTS
############################
pipeline_paths = AquaCropInputPaths(input_root = working_directory / "input", data_dir = Path(config["repo_root"]) / "INPUT/DATA")
crop_file = load_crop_parameters(pipeline_paths, crop_file_name = "MaizeGDD.CRO")

crop_calendar = pd.read_csv(pipeline_paths.crop_calendar_csv, dtype = {"location_index": str})
crop_calendar = crop_calendar.set_index("location_index")

with open(Path(__file__).parent / "parameters" / f"{parameters}.yaml") as parameter_file:
    calibrated_parameters = yaml.safe_load(parameter_file)

#newer calibration changes these 
if "RootShape" in calibrated_parameters:
    crop_file[37] = calibrated_parameters.pop("RootShape")
if "SmaxTopQuarter" in calibrated_parameters:
    crop_file[38] = calibrated_parameters.pop("SmaxTopQuarter")

############################
# RUN EVERY CELL
############################
yield_tables = []
failed_cells = []

for cell_num, loc_id in enumerate(location_ids):
    if cell_num % 10 == 0:
        print(f"Cell {cell_num} / {len(location_ids)}")

    aquacrop_patches.season_totals.clear()
    

    try:
        cell = crop_calendar.loc[loc_id]
        soil_inputs = get_location_soil_inputs(loc_id, soil_csv = pipeline_paths.soil_input_csv)

        yearly_yields = run_aquacrop_simulation(
            location_index = loc_id,
            irrigation_method = irrigation_method,
            start_year = start_year,
            end_year = last_year,
            planting_date = int(cell[f"planting_{calendar}_{management}"]),
            harvest_date = int(cell[f"harvest_{calendar}_{management}"]),
            sand_perc = soil_inputs["sand_perc"],
            clay_perc = soil_inputs["clay_perc"],
            silt_perc = soil_inputs["silt_perc"],
            soil_depth_bounds = soil_inputs["soil_depth_bounds"],
            Fert_or_not = False,
            input_paths = pipeline_paths,
            crop_para = crop_file,
            parameter_mode = "customized",
            customized_parameters = calibrated_parameters,
            climate_start_year = start_year,
            co2_file_name = config["co2_file"]
        )

        #One row per year
        cell_table = pd.DataFrame(aquacrop_patches.season_totals)
        cell_table["transpiration_ratio"] = cell_table["transpiration_ratio"] / cell_table["season_days"]
        cell_table["latitude"] = cell["latitude"]
        cell_table["longitude"] = cell["longitude"]
        cell_table["year"] = simulation_years
        cell_table["yield"] = yearly_yields

        yield_tables.append(cell_table[cell_table["year"] >= first_year])

    except Exception as error:
        print(f"Cell {loc_id} FAILED: {error}")
        failed_cells.append(loc_id)

############################
# SAVE
############################
print(f"{len(yield_tables)} cells done, {len(failed_cells)} failed")

if len(failed_cells) == 0:
    all_yields = pd.concat(yield_tables, ignore_index = True)
    all_yields.to_csv(output_file, index = False)
