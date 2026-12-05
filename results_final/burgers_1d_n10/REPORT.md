# Shots to reach target error: burgers_1d_n10

## test

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 1.03e+05 | 6.4e+05 | 2.56e+06 | not reached |
| FSR-paper | 2.64e+04 | 4.34e+05 | 6.6e+06 | not reached |
| FSR-paper-lstsq | 2.68e+04 | 2.89e+05 | 2.69e+06 | not reached |
| FSR-diff | 1.11e+04 | 1.25e+05 | 8.68e+05 | 3.82e+06 |
| AIQT-R(global) | 1.69e+04 | 2.05e+05 | 1.18e+06 | not reached |
| AIQT-R(distance+ext) | 1.1e+04 | 1.25e+05 | 7.12e+05 | 3.71e+06 |
| AIQT-R(pair+ext) | 1.08e+04 | 1.23e+05 | 7.02e+05 | 3.86e+06 |
| AIQT-R(pair_local) | 1.67e+04 | 2.08e+05 | 1.16e+06 | not reached |
| PODR | 3.04e+04 | 7.35e+05 | not reached | not reached |
| FSR-mirror | 1.05e+04 | 1.24e+05 | 8.43e+05 | 3.83e+06 |
| AIQT-R(pair+mirror) | 1.1e+04 | 1.25e+05 | 8.12e+05 | not reached |

## test_extrap

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 1.03e+05 | 6.4e+05 | 2.56e+06 | not reached |
| FSR-paper | 7.24e+04 | 9.27e+05 | not reached | not reached |
| FSR-paper-lstsq | 6.41e+04 | 2e+06 | not reached | not reached |
| FSR-diff | 3.66e+04 | 4.98e+05 | 3.15e+06 | not reached |
| AIQT-R(global) | 4.41e+04 | not reached | not reached | not reached |
| AIQT-R(distance+ext) | 3.66e+04 | 1.27e+06 | 3.15e+06 | not reached |
| AIQT-R(pair+ext) | 3.69e+04 | 1.28e+06 | 3.16e+06 | not reached |
| AIQT-R(pair_local) | 4.66e+04 | not reached | not reached | not reached |
| PODR | 1.67e+05 | 7e+06 | not reached | not reached |
| FSR-mirror | 3.7e+04 | 5.01e+05 | 3.29e+06 | not reached |
| AIQT-R(pair+mirror) | 3.69e+04 | not reached | not reached | not reached |


## Learned transforms

Max deviation of the learned multipliers from the QFT point (all 1; global: theta/2pi = 1) and from the Hadamard point (all 0).

| method | M | dev. from QFT | dev. from Hadamard | lands at | val loss |
| --- | --- | --- | --- | --- | --- |
| AIQT-R(global) | 8 | 0.00196 | 0.998 | other | 1.203e-03 |
| AIQT-R(global) | 16 | 0.00135 | 1 | other | 1.284e-03 |
| AIQT-R(global) | 32 | 1 | 0 | Hadamard | 1.074e-03 |
| AIQT-R(global) | 64 | 1 | 0 | Hadamard | 8.488e-04 |
| AIQT-R(global) | 128 | 1 | 0 | Hadamard | 1.332e-03 |
| AIQT-R(distance+ext) | 8 | 0 | 1 | QFT | 3.375e-03 |
| AIQT-R(distance+ext) | 16 | 0 | 1 | QFT | 9.066e-04 |
| AIQT-R(distance+ext) | 32 | 0 | 1 | QFT | 7.014e-04 |
| AIQT-R(distance+ext) | 64 | 0 | 1 | QFT | 1.274e-03 |
| AIQT-R(distance+ext) | 128 | 0 | 1 | QFT | 2.552e-03 |
| AIQT-R(pair+ext) | 8 | 0.0431 | 1.02 | other | 3.371e-03 |
| AIQT-R(pair+ext) | 16 | 0 | 1 | QFT | 9.066e-04 |
| AIQT-R(pair+ext) | 32 | 0 | 1 | QFT | 7.014e-04 |
| AIQT-R(pair+ext) | 64 | 0 | 1 | QFT | 1.274e-03 |
| AIQT-R(pair+ext) | 128 | 0 | 1 | QFT | 2.552e-03 |
| AIQT-R(pair_local) | 8 | 0 | 1 | QFT | 1.204e-03 |
| AIQT-R(pair_local) | 16 | 0 | 1 | QFT | 1.284e-03 |
| AIQT-R(pair_local) | 32 | 1 | 8.62e-05 | Hadamard | 1.074e-03 |
| AIQT-R(pair_local) | 64 | 1 | 3.85e-07 | Hadamard | 8.488e-04 |
| AIQT-R(pair_local) | 128 | 1 | 3.21e-08 | Hadamard | 1.332e-03 |
| AIQT-R(pair+mirror) | 8 | 0.99 | 1.6 | other | 3.356e-03 |
| AIQT-R(pair+mirror) | 16 | 0.937 | 1.1 | other | 9.337e-04 |
| AIQT-R(pair+mirror) | 32 | 1 | 1.68 | other | 6.925e-04 |
| AIQT-R(pair+mirror) | 64 | 1.1 | 1.68 | other | 9.263e-04 |
| AIQT-R(pair+mirror) | 128 | 1 | 0 | Hadamard | 9.916e-04 |
