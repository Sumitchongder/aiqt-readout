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

## 2. Run on the HPC (IITJ, Slurm)

Never run computations on the login node; everything that computes goes through `sbatch`. Partitions: `test` (4 h limit) for setup and smoke tests, `small` (default, 5 days) for the studies. Python comes from the cluster module `python/3.11.7-gcc-12.2.0-5lq34nv` plus a virtual environment in `/scratch/data/$USER/venvs/aiqtr`.

```bash
ssh m25iqt013@hpclogin.iitj.ac.in
cd /scratch/data/m25iqt013
git clone https://github.com/Sumitchongder/aiqt-readout.git    # creates aiqt-readout/
cd aiqt-readout && mkdir -p logs

sbatch hpc/00_setup_env.sbatch        # one time (test partition)
squeue -u $USER
tail logs/setup_*.log                 # must end with "OK 0.1.0 ..."

sbatch hpc/01_smoke.sbatch            # tests + tiny end-to-end run (test partition)
tail logs/smoke_*.log

bash hpc/submit_pipeline.sh           # all studies on the small partition + 5-seed kill test
squeue -u $USER

cat results/burgers_1d_killtest/KILL_TEST.md
cat results/burgers_1d_killtest/REPORT.md
```

After changing code on your laptop: `git push` there, then `git pull` here before submitting.

Copy results to the laptop (PowerShell):

```powershell
scp -r m25iqt013@hpclogin.iitj.ac.in:/scratch/data/m25iqt013/aiqt-readout/results E:\Projects\aiqt-readout\results_hpc
```

If the setup job stops with "cannot reach pypi.org", the compute nodes have no internet: ask the HPC administrators how packages should be installed rather than installing on the login node.

## 3. Hardware study in one go (laptop, not the HPC login node)

All circuits are submitted as **one Runtime job** and run back to back on the same calibration.

```powershell
Set-Location "E:\Projects\aiqt-readout"
python -m venv .venv; .\.venv\Scripts\Activate.ps1          # once; if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[qpu]"
python -c "from qiskit_ibm_runtime import QiskitRuntimeService as S; S.save_account(channel='ibm_quantum_platform', token='<YOUR_API_KEY>', set_as_default=True)"

python scripts\run_qpu.py --mode simulate                    # rehearsal on a noisy fake backend (free, a few minutes)
python scripts\run_qpu.py --mode qpu                         # the real run (least-busy backend, 20k shots/circuit, ~5-6 min QPU)
python scripts\run_qpu.py --mode qpu --backend ibm_fez       # or a specific backend
python scripts\run_qpu.py --mode qpu --resume <job id>       # collect a job if the terminal was closed while waiting
```

The script refuses to submit if its estimate exceeds `--max-seconds` (default 540 s, for the Open plan's 10 minutes per month). On a plan with more time, raise both: `--shots 100000 --max-seconds 3000`. The notebook `notebooks/qpu_execution.ipynb` runs the same routine. Outputs go to `results/qpu/<timestamp>_<mode>/`: `REPORT_QPU.md`, `summary.json`, `raw.json` (job ID, usage, qubit layouts), `shots.npz` (every shot), `isa_circuits.qpy`, `backend_properties.json` and figures. Never commit your token.

## 4. Local development

```bash
pytest -q                                  # all tests
ruff check src tests
aiqtr all configs/smoke.yaml               # ~1 minute
python scripts/reproduce_fsr.py            # FSR fidelity check vs the published RMSEs
```
