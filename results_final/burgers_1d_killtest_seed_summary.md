# Seed spread: burgers_1d_killtest (5 seeds)

## test

| ratio | target | median | min | max | per seed |
| --- | --- | --- | --- | --- | --- |
| kill ratio (best FSR / AIQT-R(pair+ext)) | 0.05 | 1.00 | 0.98 | 1.04 | 1.02, 0.98, 0.98, 1.04, 1.00 |
| kill ratio (best FSR / AIQT-R(pair+ext)) | 0.02 | 1.00 | 0.98 | 1.03 | 1.00, 1.01, 0.99, 0.98, 1.03 |
| kill ratio (best FSR / AIQT-R(pair+ext)) | 0.01 | 1.00 | 0.98 | 1.01 | 1.01, 0.99, 1.00, 0.98, 1.01 |
| kill ratio (best FSR / AIQT-R(pair+ext)) | 0.005 | 0.99 | 0.99 | 1.01 | 0.99, 0.99, 0.99, 0.99, 1.01 |
| estimator gain (FSR-paper / FSR-diff) | 0.05 | 2.31 | 1.82 | 2.62 | 2.31, 2.62, 2.45, 1.87, 1.82 |
| estimator gain (FSR-paper / FSR-diff) | 0.02 | 3.05 | 2.19 | 3.72 | 2.19, 3.22, 3.05, 3.72, 2.67 |
| estimator gain (FSR-paper / FSR-diff) | 0.01 | 6.22 | 3.32 | inf | 6.94, inf, 3.32, 6.22, 5.47 |
| estimator gain (FSR-paper / FSR-diff) | 0.005 | inf | inf | inf | inf, inf, inf, inf, inf |
| block vs RSR (RSR / FSR-diff) | 0.05 | 2.31 | 2.11 | 2.49 | 2.31, 2.25, 2.49, 2.44, 2.11 |
| block vs RSR (RSR / FSR-diff) | 0.02 | 1.19 | 1.09 | 1.27 | 1.27, 1.14, 1.19, 1.26, 1.09 |
| block vs RSR (RSR / FSR-diff) | 0.01 | 0.67 | 0.60 | 0.89 | 0.89, 0.63, 0.67, 0.87, 0.60 |
| block vs RSR (RSR / FSR-diff) | 0.005 | 0.62 | 0.57 | 0.67 | 0.67, 0.62, 0.57, 0.65, 0.59 |

## test_extrap

| ratio | target | median | min | max | per seed |
| --- | --- | --- | --- | --- | --- |
| kill ratio (best FSR / AIQT-R(pair+ext)) | 0.05 | 0.99 | 0.98 | 1.02 | 0.99, 1.02, 0.99, 0.98, 1.00 |
| kill ratio (best FSR / AIQT-R(pair+ext)) | 0.02 | 1.00 | 0.80 | 1.01 | 1.00, 0.80, 1.00, 1.01, 1.00 |
| kill ratio (best FSR / AIQT-R(pair+ext)) | 0.01 | 1.00 | 0.99 | 1.01 | 1.00, 0.99, 1.01, 1.00, 1.00 |
| kill ratio (best FSR / AIQT-R(pair+ext)) | 0.005 | n/a | n/a | n/a | nan, nan, nan, nan, nan |
| estimator gain (FSR-paper / FSR-diff) | 0.05 | 2.08 | 1.56 | 2.66 | 1.56, 1.88, 2.66, 2.10, 2.08 |
| estimator gain (FSR-paper / FSR-diff) | 0.02 | 3.59 | 2.43 | 4.67 | 2.43, 4.67, 3.59, 3.46, 4.60 |
| estimator gain (FSR-paper / FSR-diff) | 0.01 | inf | inf | inf | inf, inf, inf, inf, inf |
| estimator gain (FSR-paper / FSR-diff) | 0.005 | n/a | n/a | n/a | nan, nan, nan, nan, nan |
| block vs RSR (RSR / FSR-diff) | 0.05 | 0.80 | 0.71 | 1.31 | 0.71, 0.80, 0.72, 1.31, 1.02 |
| block vs RSR (RSR / FSR-diff) | 0.02 | 0.21 | 0.13 | 0.43 | 0.13, 0.15, 0.34, 0.43, 0.21 |
| block vs RSR (RSR / FSR-diff) | 0.01 | 0.25 | 0.21 | 0.29 | 0.21, 0.24, 0.25, 0.29, 0.26 |
| block vs RSR (RSR / FSR-diff) | 0.005 | 0.00 | 0.00 | 0.00 | 0.00, 0.00, 0.00, 0.00, 0.00 |

`inf`: only the denominator method reached the target; `0.00`: only the numerator did; `nan`: neither did (excluded from median/min/max). Shots are interpolated crossings of the mean-error curve.
