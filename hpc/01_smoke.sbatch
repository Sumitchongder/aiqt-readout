#!/bin/bash
#SBATCH --job-name=aiqtr_smoke
#SBATCH --partition=test            # IITJ test partition (4 h limit)
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=6gb
#SBATCH --time=00:30:00
#SBATCH --output=logs/smoke_%j.log
# Unit tests + a tiny end-to-end run. Must pass before submitting the big jobs.
set -euo pipefail
source "${REPO_DIR:-/scratch/data/${USER}/aiqt-readout}/hpc/env.sh"
python -m pytest -q
aiqtr all configs/smoke.yaml --workers "${SLURM_CPUS_PER_TASK}"
