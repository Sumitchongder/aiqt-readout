# Shots to reach target error: burgers_1d_killtest_pilot

## test

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 2.54e+04 | 1.58e+05 | 6.3e+05 | 2.55e+06 |
| FSR-paper | 2.32e+04 | 1.98e+05 | not reached | not reached |
| FSR-paper-lstsq | 2.58e+04 | 3.14e+05 | 4.21e+06 | not reached |
| FSR-diff | 1.05e+04 | 1.27e+05 | 6.19e+05 | 3.74e+06 |
| AIQT-R(global) | 1.62e+04 | 2e+05 | 9.96e+05 | not reached |
| AIQT-R(distance+ext) | 1.05e+04 | 1.26e+05 | 6.57e+05 | 3.56e+06 |
| AIQT-R(pair+ext) | 9.98e+03 | 1.26e+05 | 6.24e+05 | 3.82e+06 |
| AIQT-R(pair_local) | 1.58e+04 | 1.99e+05 | 1.1e+06 | not reached |
| PODR | 3.11e+04 | 1.06e+06 | not reached | not reached |

## test_extrap

| method | eps=0.05 | eps=0.02 | eps=0.01 | eps=0.005 |
| --- | --- | --- | --- | --- |
| RSR | 2.57e+04 | 1.6e+05 | 6.4e+05 | 2.55e+06 |
| FSR-paper | 5.7e+04 | 2.25e+06 | not reached | not reached |
| FSR-paper-lstsq | 4.72e+04 | 7.28e+05 | not reached | not reached |
| FSR-diff | 3.01e+04 | 1.06e+06 | 2.54e+06 | not reached |
| AIQT-R(global) | 5.84e+04 | 2.85e+06 | not reached | not reached |
| AIQT-R(distance+ext) | 3.29e+04 | 1.06e+06 | 2.55e+06 | not reached |
| AIQT-R(pair+ext) | 3.21e+04 | 1.05e+06 | 2.52e+06 | not reached |
| AIQT-R(pair_local) | 5.98e+04 | 2.66e+06 | not reached | not reached |
| PODR | 3.62e+05 | 6.09e+06 | not reached | not reached |
