#!/bin/bash
#SBATCH --job-name=aiqtr_setup
#SBATCH --partition=test            # EDIT: use a partition from `sinfo` (or pass -p on the sbatch line)
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8gb
#SBATCH --time=01:00:00
#SBATCH --output=logs/setup_%j.log
# One-time: installs Miniforge + a Python 3.11 env in /scratch/data/$USER (needs internet on the compute node).
set -euo pipefail
export SCRATCH_ROOT="/scratch/data/${USER}"
export REPO_DIR="${REPO_DIR:-${SCRATCH_ROOT}/aiqt-readout}"
CONDA_ROOT="${SCRATCH_ROOT}/miniforge3"
export PIP_CACHE_DIR="${SCRATCH_ROOT}/.cache/pip"
module unload python/3.7 2>/dev/null || true

if [ ! -x "${CONDA_ROOT}/bin/conda" ]; then
  cd "${SCRATCH_ROOT}"
  curl -fsSLo Miniforge3.sh "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh"
  bash Miniforge3.sh -b -p "${CONDA_ROOT}"
  rm -f Miniforge3.sh
fi
source "${CONDA_ROOT}/etc/profile.d/conda.sh"
conda env list | grep -q "^aiqtr " || conda create -y -n aiqtr python=3.11
conda activate aiqtr
python -m pip install --upgrade pip
# CPU-only PyTorch keeps the install small (no GPU needed for this project).
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
cd "${REPO_DIR}"
python -m pip install -e ".[dev,qpu]"
python -c "import aiqt_readout, torch, qiskit; print('OK', aiqt_readout.__version__, torch.__version__, qiskit.__version__)"
