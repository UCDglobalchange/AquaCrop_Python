import argparse
import yaml
import subprocess
import numpy as np
import pandas as pd
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--config", required = True)
parser.add_argument("--model", required = True)
parser.add_argument("--scenario", required = True)
parser.add_argument("--njobs", type = int, required = True)
parser.add_argument("--concurrency", type = int, default = 8, help = "Max array tasks running concurrently")
parser.add_argument("--partition", default = "high")
parser.add_argument("--account", default = "moniergrp")
parser.add_argument("--time", default = "24:00:00")
parser.add_argument("--memory", default = "8G")
parser.add_argument("--env", default = "eto_env")
arguments = parser.parse_args()

with open(arguments.config) as config_file:
    config = yaml.safe_load(config_file)

model = arguments.model 
scenario = arguments.scenario 
n_jobs = arguments.njobs

config_path = str(Path(arguments.config).resolve())
pipeline_repo_root = config["pipeline_repo_root"]
main_directory = Path(__file__).resolve().parent / "run_chunk.py"

###################
# LOAD PRE-PROCESSED CELLS
###################
working_directory = Path(config["working_root"]) / f"{model}_{scenario}"
index_map = pd.read_csv(working_directory / "index_map.csv", dtype = {"location_index" : str})
location_ids = index_map["location_index"].tolist()

####################
# CREATE FOLDERS FOR STORING OUTPUTS
####################
chunk_directory = working_directory / "chunks"
log_directory = working_directory / "logs"
yield_directory = working_directory / "yields"
for i in (chunk_directory, log_directory, yield_directory):
    i.mkdir(parents = True, exist_ok = True)

for chunk_number, chunk_cells in enumerate(np.array_split(location_ids, n_jobs)):
    chunk_file = chunk_directory / f"chunk_{chunk_number}.txt"
    chunk_file.write_text("\n".join(chunk_cells))

last_task_index = n_jobs - 1

for management in ["rainfed", "irrigated"]:
    slurm_script = f"""#!/bin/bash
#SBATCH --job-name=ac_{model}_{scenario}_{management}
#SBATCH --array=0-{last_task_index}%{arguments.concurrency}
#SBATCH --account={arguments.account}
#SBATCH --partition={arguments.partition}
#SBATCH --time={arguments.time}
#SBATCH --mem={arguments.memory}
#SBATCH --cpus-per-task=1
#SBATCH --output={log_directory}/{management}_%A_%a.out
#SBATCH --error={log_directory}/{management}_%A_%a.err

module load conda/base/latest
conda activate {arguments.env}
cd {pipeline_repo_root}

python -u {main_directory} --config {config_path} --model {model} --scenario {scenario} --chunk {chunk_directory}/chunk_${{SLURM_ARRAY_TASK_ID}}.txt --management {management}
"""
    slurm_script_path = working_directory / f"submit_{management}.sh"
    slurm_script_path.write_text(slurm_script)
    subprocess.run(["sbatch", str(slurm_script_path)])
