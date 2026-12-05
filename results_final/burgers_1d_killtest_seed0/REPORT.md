# Shots to reach target error: burgers_1d_killtest_seed0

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
