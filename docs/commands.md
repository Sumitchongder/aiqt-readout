# Commands

## 1. Push to GitHub (from your laptop)

```bash
unzip aiqt-readout.zip && cd aiqt-readout
# put your GitHub username into the README, CITATION.cff and pyproject.toml
sed -i 's/YOUR_GITHUB_USERNAME/<your-github-username>/g' README.md CITATION.cff pyproject.toml   # macOS: sed -i ''

git init -b main
git config user.name  "Aditya Kumar"
git config user.email "<email linked to your GitHub account>"
git add -A
git commit -m "aiqt-readout v0.1.0: AIQT readout benchmark, kill test, HPC and QPU tooling"

# Option A: GitHub CLI
gh auth login
gh repo create aiqt-readout --public --source=. --remote=origin --push

# Option B: create an empty repo named aiqt-readout on github.com (no README), then
git remote add origin https://github.com/<your-github-username>/aiqt-readout.git
git push -u origin main          # use a personal access token or SSH key when asked for a password
```

Optional: `pip install pre-commit && pre-commit install` (strips notebook outputs before each commit).

## 2. Run on the HPC (Slurm; per the cluster user guide)

Never run computations on the login node; every step below that computes goes through `sbatch`. Keep data in `/scratch/data/$USER`.

```bash
ssh <username>@172.25.0.81
mkdir -p /scratch/data/$USER && cd /scratch/data/$USER
git clone https://github.com/<your-github-username>/aiqt-readout.git
#   (no internet on the login node? from your laptop instead:
#    scp aiqt-readout.zip <username>@172.25.0.81:/scratch/data/<username>/  and then  unzip aiqt-readout.zip)
cd aiqt-readout
mkdir -p logs                     # Slurm writes logs here; it must exist before sbatch
sinfo                             # list partitions; use one instead of <partition> below

sbatch -p <partition> hpc/00_setup_env.sbatch     # one time: Miniforge + Python 3.11 env in /scratch
squeue -u $USER                                   # wait until it finishes
tail logs/setup_*.log                             # must end with "OK 0.1.0 ..."

sbatch -p <partition> hpc/01_smoke.sbatch         # tests + tiny end-to-end run
tail logs/smoke_*.log

PARTITION=<partition> bash hpc/submit_pipeline.sh # all studies: data -> benchmark (with dependencies) + 5-seed array
squeue -u $USER

# single study, or with overrides
sbatch -p <partition> hpc/02_data.sbatch  configs/burgers_1d_killtest.yaml
sbatch -p <partition> hpc/03_bench.sbatch configs/burgers_1d_killtest.yaml --set bench.repeats=30

# results
cat results/burgers_1d_killtest/KILL_TEST.md
cat results/burgers_1d_killtest/REPORT.md
ls  results/burgers_1d_killtest/figures/

# copy results back (run on your laptop)
scp -r <username>@172.25.0.81:/scratch/data/<username>/aiqt-readout/results ./results_hpc
```

If the setup job fails because compute nodes have no internet, ask the HPC administrators how they want Python packages installed (a shared module, or permission to install on the login node) rather than installing there on your own.

## 3. Run the QPU notebook (on your laptop, not on the HPC login node)

```bash
cd aiqt-readout
python -m venv .venv && source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[qpu]"
python -c "from qiskit_ibm_runtime import QiskitRuntimeService as S; S.save_account(channel='ibm_quantum_platform', token='<YOUR_API_KEY>', set_as_default=True)"
#   add instance='<your instance CRN>' if your account has several instances
jupyter lab notebooks/qpu_execution.ipynb
```

1. Run every cell with `MODE = "simulate"` (free; noisy fake backend). Check the circuit table and the time estimate.
2. Set `MODE = "qpu"` and `CONFIRM_QPU = True`, optionally `BACKEND_NAME = "ibm_fez"`, and run again. The default settings estimate about 70 s of QPU time; the hard cap is 540 s.
3. Outputs land in `results/qpu/<timestamp>_qpu/` (`raw_counts.json` with job IDs and QPU seconds, `summary.json`, PDFs). Commit `summary.json` and the PDFs you use in the paper; never commit your token.

## 4. Local development

```bash
pytest -q                                  # 48 tests
ruff check src tests
aiqtr all configs/smoke.yaml               # ~1 minute
python scripts/reproduce_fsr.py            # FSR fidelity check vs the published RMSEs
```
