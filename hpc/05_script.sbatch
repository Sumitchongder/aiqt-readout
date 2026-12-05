#!/bin/bash
#SBATCH --job-name=aiqtr_script
#SBATCH --partition=test
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4gb
#SBATCH --time=00:30:00
#SBATCH --output=logs/script_%j.log
# Run a short Python script inside the project environment on a compute node.
# Usage: sbatch hpc/05_script.sbatch scripts/summarize_seeds.py burgers_1d_killtest
set -euo pipefail
SCRIPT="${1:?usage: sbatch hpc/05_script.sbatch SCRIPT.py [args]}"
shift || true
source "${REPO_DIR:-/scratch/data/${USER}/aiqt-readout}/hpc/env.sh"
python "${SCRIPT}" "$@"
