#!/bin/bash
# Submits the full study with dependencies (data -> benchmark) for every config.
# Run from the repository root on the login node: this only calls sbatch, it computes nothing.
#   bash hpc/submit_pipeline.sh            # uses the partition in the scripts
#   PARTITION=compute bash hpc/submit_pipeline.sh
set -euo pipefail
P=${PARTITION:+-p ${PARTITION}}
CONFIGS=(configs/burgers_1d_killtest.yaml configs/advdiff_1d.yaml configs/burgers_1d_n10.yaml configs/cavity_2d.yaml)
for cfg in "${CONFIGS[@]}"; do
  name=$(basename "${cfg}" .yaml)
  d=$(sbatch --parsable ${P} -J "data_${name}" hpc/02_data.sbatch "${cfg}")
  b=$(sbatch --parsable ${P} -J "bench_${name}" --dependency=afterok:${d} hpc/03_bench.sbatch "${cfg}")
  echo "${name}: data job ${d}, bench job ${b}"
done
s=$(sbatch --parsable ${P} hpc/04_seeds_array.sbatch configs/burgers_1d_killtest.yaml)
echo "seed array: ${s}"
echo "Monitor with: squeue -u \$USER    Logs: logs/"
