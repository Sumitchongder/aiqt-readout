#!/bin/bash
# Common environment for all jobs. Sourced by the sbatch scripts; do not run on the login node.
# Your guide: keep data out of $HOME, use /scratch/data/$USER.
export SCRATCH_ROOT="/scratch/data/${USER}"
export REPO_DIR="${REPO_DIR:-${SCRATCH_ROOT}/aiqt-readout}"
export CONDA_ROOT="${SCRATCH_ROOT}/miniforge3"
export ENV_NAME="aiqtr"
export PIP_CACHE_DIR="${SCRATCH_ROOT}/.cache/pip"
export MPLBACKEND=Agg
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${OMP_NUM_THREADS}"

# The cluster's default python/3.7 module is too old (we need >= 3.10); keep it out of the way.
module unload python/3.7 2>/dev/null || true

if [ -f "${CONDA_ROOT}/etc/profile.d/conda.sh" ]; then
  # shellcheck disable=SC1091
  source "${CONDA_ROOT}/etc/profile.d/conda.sh"
  conda activate "${ENV_NAME}" 2>/dev/null || true
fi
cd "${REPO_DIR}" || { echo "REPO_DIR ${REPO_DIR} not found"; exit 1; }
mkdir -p logs data results
echo "host=$(hostname) job=${SLURM_JOB_ID:-none} cpus=${SLURM_CPUS_PER_TASK:-1} python=$(command -v python)"
