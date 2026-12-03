#!/bin/bash
#SBATCH --job-name=aiqtr_bench
#SBATCH --partition=small           # IITJ default partition (5-day limit)
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16gb
#SBATCH --time=08:00:00
#SBATCH --output=logs/bench_%x_%j.log
# Usage: sbatch hpc/03_bench.sbatch configs/burgers_1d_killtest.yaml [--set bench.repeats=30 ...]
# Trains AIQT, runs the shot-budget benchmark, writes REPORT.md, KILL_TEST.md and figures/.
set -euo pipefail
CONFIG="${1:?usage: sbatch hpc/03_bench.sbatch CONFIG.yaml [aiqtr options]}"
shift || true
source "${REPO_DIR:-/scratch/data/${USER}/aiqt-readout}/hpc/env.sh"
aiqtr all "${CONFIG}" --workers "${SLURM_CPUS_PER_TASK}" "$@"
