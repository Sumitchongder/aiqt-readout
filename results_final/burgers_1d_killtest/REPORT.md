# Shots to reach target error: burgers_1d_killtest

## test

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 2.56e+04 | 1.59e+05 | 6.36e+05 | 2.55e+06 |
| FSR-paper | 2.56e+04 | 2.73e+05 | 4.95e+06 | not reached |
| FSR-paper-lstsq | 2.64e+04 | 3.47e+05 | not reached | not reached |
| FSR-diff | 1.11e+04 | 1.25e+05 | 7.13e+05 | 3.83e+06 |
| AIQT-R(global) | 1.68e+04 | 2.04e+05 | 1.16e+06 | not reached |
| AIQT-R(distance+ext) | 1.1e+04 | 1.25e+05 | 7.11e+05 | 3.72e+06 |
| AIQT-R(pair+ext) | 1.09e+04 | 1.25e+05 | 7.04e+05 | 3.85e+06 |
| AIQT-R(pair_local) | 1.66e+04 | 2.11e+05 | 1.16e+06 | not reached |
| PODR | 3.01e+04 | 7.32e+05 | not reached | not reached |
| FSR-mirror | 1.05e+04 | 1.24e+05 | 8.55e+05 | 3.82e+06 |
| AIQT-R(pair+mirror) | 1.1e+04 | 1.26e+05 | 7.23e+05 | not reached |

## test_extrap

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 2.57e+04 | 1.59e+05 | 6.32e+05 | 2.55e+06 |
| FSR-paper | 5.64e+04 | 3e+06 | not reached | not reached |
| FSR-paper-lstsq | 6.42e+04 | 5.22e+06 | not reached | not reached |
| FSR-diff | 3.62e+04 | 1.23e+06 | 2.98e+06 | not reached |
| AIQT-R(global) | 4.36e+04 | not reached | not reached | not reached |
| AIQT-R(distance+ext) | 3.64e+04 | 1.23e+06 | 2.97e+06 | not reached |
| AIQT-R(pair+ext) | 3.65e+04 | 1.23e+06 | 2.98e+06 | not reached |
| AIQT-R(pair_local) | 4.34e+04 | not reached | not reached | not reached |
| PODR | 1.64e+05 | 6.81e+06 | not reached | not reached |
| FSR-mirror | 3.66e+04 | 4.89e+05 | 2.89e+06 | not reached |
| AIQT-R(pair+mirror) | 3.64e+04 | not reached | not reached | not reached |


## Learned transforms

Max deviation of the learned multipliers from the QFT point (all 1; global: theta/2pi = 1) and from the Hadamard point (all 0).

| method | M | dev. from QFT | dev. from Hadamard | lands at | val loss |
| --- | --- | --- | --- | --- | --- |
| AIQT-R(global) | 4 | 0.0221 | 1.02 | other | 3.760e-03 |
| AIQT-R(global) | 8 | 0.00197 | 0.998 | other | 1.199e-03 |
| AIQT-R(global) | 16 | 0.00139 | 1 | other | 1.283e-03 |
| AIQT-R(global) | 32 | 1 | 0 | Hadamard | 1.061e-03 |
| AIQT-R(global) | 64 | 1 | 0 | Hadamard | 8.364e-04 |
| AIQT-R(distance+ext) | 4 | 0 | 1 | QFT | 1.286e-02 |
| AIQT-R(distance+ext) | 8 | 0 | 1 | QFT | 3.332e-03 |
| AIQT-R(distance+ext) | 16 | 0 | 1 | QFT | 8.924e-04 |
| AIQT-R(distance+ext) | 32 | 0 | 1 | QFT | 6.982e-04 |
| AIQT-R(distance+ext) | 64 | 0 | 1 | QFT | 1.278e-03 |
| AIQT-R(pair+ext) | 4 | 0.197 | 1.03 | other | 1.238e-02 |
| AIQT-R(pair+ext) | 8 | 0.0372 | 1.03 | other | 3.326e-03 |
| AIQT-R(pair+ext) | 16 | 0 | 1 | QFT | 8.924e-04 |
| AIQT-R(pair+ext) | 32 | 0 | 1 | QFT | 6.982e-04 |
| AIQT-R(pair+ext) | 64 | 0 | 1 | QFT | 1.278e-03 |
| AIQT-R(pair_local) | 4 | 0 | 1 | QFT | 3.749e-03 |
| AIQT-R(pair_local) | 8 | 0 | 1 | QFT | 1.200e-03 |
| AIQT-R(pair_local) | 16 | 0 | 1 | QFT | 1.283e-03 |
| AIQT-R(pair_local) | 32 | 1 | 8.62e-05 | Hadamard | 1.061e-03 |
| AIQT-R(pair_local) | 64 | 1 | 3.85e-07 | Hadamard | 8.364e-04 |
| AIQT-R(pair+mirror) | 4 | 0.972 | 1.31 | other | 1.188e-02 |
| AIQT-R(pair+mirror) | 8 | 0.948 | 1.14 | other | 3.348e-03 |
| AIQT-R(pair+mirror) | 16 | 0.768 | 1.03 | other | 9.294e-04 |
| AIQT-R(pair+mirror) | 32 | 0.895 | 1.08 | other | 6.994e-04 |
| AIQT-R(pair+mirror) | 64 | 0.671 | 1.55 | other | 1.067e-03 |
