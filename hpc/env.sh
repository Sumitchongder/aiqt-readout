#!/bin/bash
# Common environment for all jobs (sourced by the sbatch scripts; do not run work on the login node).
# IITJ HPC: data lives in /scratch/data/$USER; Python comes from the cluster module
# python/3.11.7 plus a virtual environment created by hpc/00_setup_env.sbatch.
export SCRATCH_ROOT="/scratch/data/${USER}"
export REPO_DIR="${REPO_DIR:-${SCRATCH_ROOT}/aiqt-readout}"
export PY_MODULE="${PY_MODULE:-python/3.11.7-gcc-12.2.0-5lq34nv}"
export VENV_DIR="${VENV_DIR:-${SCRATCH_ROOT}/venvs/aiqtr}"
export PIP_CACHE_DIR="${SCRATCH_ROOT}/.cache/pip"
export MPLBACKEND=Agg
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${OMP_NUM_THREADS}"

# The default python/3.7 and python/3.10 modules would shadow 3.11.
module unload python/3.7 python/3.8 python/3.10 2>/dev/null || true
module load "${PY_MODULE}" || { echo "ERROR: could not load module ${PY_MODULE} (check: module avail python)"; exit 1; }

if [ -f "${VENV_DIR}/bin/activate" ]; then
  # shellcheck disable=SC1091
  source "${VENV_DIR}/bin/activate"
fi
cd "${REPO_DIR}" || { echo "ERROR: REPO_DIR ${REPO_DIR} not found"; exit 1; }
mkdir -p logs data results
echo "host=$(hostname) job=${SLURM_JOB_ID:-none} cpus=${SLURM_CPUS_PER_TASK:-1} python=$(command -v python) ($(python --version 2>&1))"
