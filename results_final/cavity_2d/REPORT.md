# Shots to reach target error: cavity_2d

## test

| method | eps=0.05 | eps=0.02 | eps=0.01 |
| --- | --- | --- | --- |
| RSR | 1.05e+05 | 6.49e+05 | 2.61e+06 |
| FSR-paper | not reached | not reached | not reached |
| FSR-paper-lstsq | not reached | not reached | not reached |
| FSR-diff | not reached | not reached | not reached |
| AIQT-R(pair+ext) | not reached | not reached | not reached |
| PODR | 3.82e+03 | 2.92e+04 | 1.19e+05 |
| FSR-mirror | not reached | not reached | not reached |
| AIQT-R(pair+mirror) | not reached | not reached | not reached |

## test_extrap

| method | eps=0.05 | eps=0.02 | eps=0.01 |
| --- | --- | --- | --- |
| RSR | 1.04e+05 | 6.79e+05 | 2.67e+06 |
| FSR-paper | not reached | not reached | not reached |
| FSR-paper-lstsq | not reached | not reached | not reached |
| FSR-diff | not reached | not reached | not reached |
| AIQT-R(pair+ext) | not reached | not reached | not reached |
| PODR | 3.74e+06 | 5.86e+06 | 8.23e+06 |
| FSR-mirror | not reached | not reached | not reached |
| AIQT-R(pair+mirror) | not reached | not reached | not reached |


## Learned transforms

Max deviation of the learned multipliers from the QFT point (all 1; global: theta/2pi = 1) and from the Hadamard point (all 0).

| method | M | dev. from QFT | dev. from Hadamard | lands at | val loss |
| --- | --- | --- | --- | --- | --- |
| AIQT-R(pair+ext) | 2 | 0.914 | 1.91 | other | 7.326e-01 |
| AIQT-R(pair+ext) | 4 | 4.79 | 5.79 | other | 1.469e-01 |
| AIQT-R(pair+ext) | 8 | 2.94 | 1.97 | other | 8.628e-02 |
| AIQT-R(pair+ext) | 16 | 0 | 1 | QFT | 7.881e-02 |
| AIQT-R(pair+mirror) | 2 | 1.31 | 2.31 | other | 7.452e-01 |
| AIQT-R(pair+mirror) | 4 | 0.948 | 1.34 | other | 1.196e-01 |
| AIQT-R(pair+mirror) | 8 | 0.664 | 1.46 | other | 3.455e-02 |
| AIQT-R(pair+mirror) | 16 | 0.748 | 1.6 | other | 1.074e-02 |
