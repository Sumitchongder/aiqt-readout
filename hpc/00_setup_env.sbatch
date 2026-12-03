#!/bin/bash
#SBATCH --job-name=aiqtr_setup
#SBATCH --partition=test            # IITJ: test (4 h limit) for setup; small is the default partition
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8gb
#SBATCH --time=01:00:00
#SBATCH --output=logs/setup_%j.log
# One-time: virtual environment from the cluster's Python 3.11 module, in /scratch/data/$USER/venvs/aiqtr.
# Needs internet access from the compute node (checked first).
set -euo pipefail
source "${REPO_DIR:-/scratch/data/${USER}/aiqt-readout}/hpc/env.sh"

if ! curl -fsS --max-time 15 -o /dev/null https://pypi.org/simple/; then
  echo "ERROR: this compute node cannot reach pypi.org. Ask the HPC admins how packages should be installed."
  exit 2
fi

if [ ! -f "${VENV_DIR}/bin/activate" ]; then
  mkdir -p "$(dirname "${VENV_DIR}")"
  python -m venv "${VENV_DIR}"
fi
source "${VENV_DIR}/bin/activate"
python -m pip install --upgrade pip wheel
# CPU-only PyTorch keeps the install small (no GPU is needed for this project).
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e ".[dev,qpu]"
python -c "import aiqt_readout, torch, qiskit; print('OK', aiqt_readout.__version__, torch.__version__, qiskit.__version__)"
