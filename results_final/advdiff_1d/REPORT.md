# Shots to reach target error: advdiff_1d

## test

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 2.59e+04 | 1.59e+05 | 6.37e+05 | 2.55e+06 |
| FSR-paper | 3.63e+04 | 1.54e+06 | not reached | not reached |
| FSR-paper-lstsq | 3.6e+04 | 7.39e+05 | not reached | not reached |
| FSR-diff | 1.45e+04 | 1.15e+05 | 5.09e+05 | 2.67e+06 |
| AIQT-R(pair+ext) | 1.44e+04 | 1.17e+05 | 5.09e+05 | 2.71e+06 |
| PODR | 9.62e+04 | 7.01e+05 | 5.46e+06 | not reached |
| FSR-mirror | 1.45e+04 | 1.17e+05 | 5.21e+05 | 3.1e+06 |
| AIQT-R(pair+mirror) | 1.46e+04 | 1.18e+05 | 5.34e+05 | 3.11e+06 |

## test_extrap

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 2.6e+04 | 1.59e+05 | 6.33e+05 | 2.54e+06 |
| FSR-paper | 4.54e+04 | 4.66e+06 | not reached | not reached |
| FSR-paper-lstsq | 3.67e+04 | 3.74e+06 | not reached | not reached |
| FSR-diff | 1.39e+04 | 1.3e+05 | 8.3e+05 | 5.77e+06 |
| AIQT-R(pair+ext) | 1.41e+04 | 1.3e+05 | 8.36e+05 | not reached |
| PODR | not reached | not reached | not reached | not reached |
| FSR-mirror | 1.42e+04 | 1.41e+05 | 1.14e+06 | 6.98e+06 |
| AIQT-R(pair+mirror) | 1.42e+04 | 1.36e+05 | 1.02e+06 | 6.94e+06 |


## Learned transforms

Max deviation of the learned multipliers from the QFT point (all 1; global: theta/2pi = 1) and from the Hadamard point (all 0).

| method | M | dev. from QFT | dev. from Hadamard | lands at | val loss |
| --- | --- | --- | --- | --- | --- |
| AIQT-R(pair+ext) | 4 | 10.5 | 9.53 | other | 1.492e-01 |
| AIQT-R(pair+ext) | 8 | 0.503 | 1.5 | other | 3.555e-02 |
| AIQT-R(pair+ext) | 16 | 0 | 1 | QFT | 1.148e-03 |
| AIQT-R(pair+ext) | 32 | 0 | 1 | QFT | 6.414e-04 |
| AIQT-R(pair+ext) | 64 | 0 | 1 | QFT | 1.277e-03 |
| AIQT-R(pair+mirror) | 4 | 2.59 | 3.59 | other | 1.455e-01 |
| AIQT-R(pair+mirror) | 8 | 1.07 | 2.07 | other | 3.197e-02 |
| AIQT-R(pair+mirror) | 16 | 0.865 | 1.09 | other | 1.195e-03 |
| AIQT-R(pair+mirror) | 32 | 0.865 | 1.05 | other | 6.432e-04 |
| AIQT-R(pair+mirror) | 64 | 0.0877 | 1.06 | other | 1.269e-03 |
