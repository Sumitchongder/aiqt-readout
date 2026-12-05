# Shots to reach target error: burgers_1d_killtest_seed2

## test

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 2.56e+04 | 1.6e+05 | 6.37e+05 | 2.54e+06 |
| FSR-paper | 2.52e+04 | 4.07e+05 | 3.14e+06 | not reached |
| FSR-paper-lstsq | 2.52e+04 | 3.87e+05 | 3.95e+06 | not reached |
| FSR-diff | 1.03e+04 | 1.34e+05 | 9.46e+05 | 4.46e+06 |
| AIQT-R(global) | 1.59e+04 | 2.22e+05 | 1.48e+06 | not reached |
| AIQT-R(distance+ext) | 1.02e+04 | 1.34e+05 | 8.99e+05 | 4.41e+06 |
| AIQT-R(pair+ext) | 1.05e+04 | 1.35e+05 | 9.49e+05 | 4.52e+06 |
| AIQT-R(pair_local) | 1.57e+04 | 2.22e+05 | 1.42e+06 | not reached |
| PODR | 3.08e+04 | 8.05e+05 | not reached | not reached |

## test_extrap

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 2.56e+04 | 1.59e+05 | 6.34e+05 | 2.55e+06 |
| FSR-paper | 9.43e+04 | 1.68e+06 | not reached | not reached |
| FSR-paper-lstsq | 8.79e+04 | 2.3e+06 | not reached | not reached |
| FSR-diff | 3.54e+04 | 4.69e+05 | 2.52e+06 | not reached |
| AIQT-R(global) | 4.38e+04 | not reached | not reached | not reached |
| AIQT-R(distance+ext) | 3.52e+04 | 4.69e+05 | 2.55e+06 | not reached |
| AIQT-R(pair+ext) | 3.57e+04 | 4.69e+05 | 2.49e+06 | not reached |
| AIQT-R(pair_local) | 2.98e+04 | not reached | not reached | not reached |
| PODR | 1.65e+05 | 6.13e+06 | not reached | not reached |
