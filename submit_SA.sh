#!/bin/bash -l
#
# Slurm array template for evaluating Sobol sensitivity-analysis samples.
#
# Before submitting:
#   1. Run: python run_sensitivity.py generate
#   2. Note the printed suggested_slurm_array value.
#   3. Replace the --array value below, for example: #SBATCH --array=1-20
#   4. Update account, partition, memory, time, and email settings for your HPC.

#SBATCH --job-name=SA_AquaCrop
#SBATCH --account=YOUR_ACCOUNT
#SBATCH --partition=YOUR_PARTITION
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=7-00:00:00
#SBATCH --array=1-N
#SBATCH --output=slurm_log/sa_%A_%a.out
#SBATCH --error=slurm_log/sa_%A_%a.err

set -euo pipefail

cd /path/to/AC_github
mkdir -p slurm_log

# Optional: activate your environment here.
# module load python
# conda activate YOUR_ENV

python -u run_sensitivity.py evaluate --trial-id "${SLURM_ARRAY_TASK_ID}"
