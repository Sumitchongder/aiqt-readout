#!/bin/bash
#SBATCH --job-name=aiqtr_seeds
#SBATCH --partition=small           # IITJ default partition (5-day limit)
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16gb
#SBATCH --time=08:00:00
#SBATCH --array=0-4                 # 5 independent dataset/training seeds
#SBATCH --output=logs/seeds_%A_%a.log
# Robustness: repeat a benchmark with independent data and training seeds.
# Usage: sbatch hpc/04_seeds_array.sbatch configs/burgers_1d_killtest.yaml
set -euo pipefail
CONFIG="${1:?usage}"
source "${REPO_DIR:-/scratch/data/${USER}/aiqt-readout}/hpc/env.sh"
NAME="$(python -c "import yaml,sys; print(yaml.safe_load(open('${CONFIG}'))['name'])")_seed${SLURM_ARRAY_TASK_ID}"
aiqtr all "${CONFIG}" --workers "${SLURM_CPUS_PER_TASK}" --set name="${NAME}" dataset.seed="${SLURM_ARRAY_TASK_ID}" bench.seed="$((1234 + SLURM_ARRAY_TASK_ID))"
