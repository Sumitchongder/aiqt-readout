#!/bin/bash
# Submit data -> benchmark job pairs on the IITJ `test` partition (4 h wall, 16 CPUs per user).
# Run from the repository root on the login node: it only calls sbatch.
#   bash hpc/submit_test.sh configs/cavity_2d_64.yaml configs/advdiff_1d.yaml
# Data that already exists is loaded from data/ in seconds; trained transforms are reused from
# results/<name>/params/, so reruns only train methods that are new.
set -euo pipefail
[ "$#" -ge 1 ] || { echo "usage: bash hpc/submit_test.sh CONFIG.yaml [CONFIG.yaml ...]"; exit 1; }
mkdir -p logs
for cfg in "$@"; do
  [ -f "${cfg}" ] || { echo "no such config: ${cfg}"; exit 1; }
  name=$(basename "${cfg}" .yaml)
  d=$(sbatch --parsable -p test -t 01:00:00 -J "data_${name}" hpc/02_data.sbatch "${cfg}")
  b=$(sbatch --parsable -p test -t 04:00:00 -J "bench_${name}" --dependency=afterok:${d} hpc/03_bench.sbatch "${cfg}")
  echo "${name}: data job ${d}, bench job ${b}"
done
echo "Monitor with: squeue -u \$USER"
