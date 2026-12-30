import yaml
import argparse
import subprocess
from pathlib import Path
import pandas as pd
import numpy as np

##################
# PARSER
##################
parser = argparse.ArgumentParser()
parser.add_argument("--config", default = str(Path(__file__).parent / "config.yaml"))
parser.add_argument("--scenario", required = True)
parser.add_argument("--member", required = True, help = "Folder name, for example ensemble6")
parser.add_argument("--parameters", default = "wu2025", help = "File name in arise/parameters")
parser.add_argument("--calendar", default = "ggcmi", choices = ["ggcmi", "sage"])
parser.add_argument("--njobs", type = int, default = 100)
parser.add_argument("--concurrency", type = int, default = 20, help = "how many jobs can run at once")
parser.add_argument("--project", default = "pk-general")
parser.add_argument("--time", default = "12:00:00")
parser.add_argument("--memory", default = "4G")
parser.add_argument("--env", default = "regrid")
arguments = parser.parse_args()

with open(arguments.config) as config_file:
    config = yaml.safe_load(config_file)

scenario = arguments.scenario
member = arguments.member
parameters = arguments.parameters
calendar = arguments.calendar
n_jobs = arguments.njobs

config_path = str(Path(arguments.config).resolve())
repo_root = config["repo_root"]
main_directory = Path(__file__).resolve().parent / "run_chunk.py"


#################################
# LOAD PRE-PROCESSED CELLS
#################################
working_directory = Path(config["working_root"]) / scenario / member
crop_calendar = pd.read_csv(working_directory / "input" / "crop_calendar.csv", dtype = {"location_index": str})
location_ids = crop_calendar["location_index"].tolist()

########################################
# CREATE FOLDERS FOR STORING OUTPUTS
########################################
chunk_directory = working_directory / "chunks"
log_directory = working_directory / "logs"
yield_directory = working_directory / f"yields_{parameters}_{calendar}"
for i in (chunk_directory, log_directory, yield_directory):
    i.mkdir(parents = True, exist_ok = True)

for chunk_number, chunk_cells in enumerate(np.array_split(location_ids, n_jobs), start = 1):
    chunk_file = chunk_directory / f"chunk_{chunk_number}_of_{n_jobs}.txt"
    chunk_file.write_text("\n".join(chunk_cells))

####################
# SUBMIT JOBS
####################
for management in ["rainfed", "irrigated"]:
    job_script = f"""#!/bin/bash -l
#$ -N ac_{scenario}_{member}_{management}
#$ -t 1-{n_jobs}
#$ -tc {arguments.concurrency}
#$ -P {arguments.project}
#$ -l h_rt={arguments.time}
#$ -l mem_per_core={arguments.memory}
#$ -j y
#$ -o {log_directory}

module unload python3
module load miniconda
conda activate {arguments.env}
export PYTHONNOUSERSITE=1
export OMP_NUM_THREADS=1
export PYTHONPATH={repo_root}
cd {repo_root}

python3 -u {main_directory} --config {config_path} --scenario {scenario} --member {member} --parameters {parameters} --calendar {calendar} --chunk {chunk_directory}/chunk_${{SGE_TASK_ID}}_of_{n_jobs}.txt --management {management}
"""
    job_script_path = working_directory / f"submit_{management}_{parameters}_{calendar}.sh"
    job_script_path.write_text(job_script)
    subprocess.run(["qsub", str(job_script_path)])