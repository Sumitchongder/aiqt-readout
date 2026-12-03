#!/bin/bash
#SBATCH --job-name=aiqtr_data
#SBATCH --partition=small           # IITJ default partition (5-day limit)
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16          # snapshots are solved in parallel, one per core
#SBATCH --mem=16gb
#SBATCH --time=02:00:00
#SBATCH --output=logs/data_%x_%j.log
# Usage: sbatch hpc/02_data.sbatch configs/burgers_1d_killtest.yaml
set -euo pipefail
CONFIG="${1:?usage: sbatch hpc/02_data.sbatch CONFIG.yaml}"
source "${REPO_DIR:-/scratch/data/${USER}/aiqt-readout}/hpc/env.sh"
aiqtr data "${CONFIG}" --workers "${SLURM_CPUS_PER_TASK}"
