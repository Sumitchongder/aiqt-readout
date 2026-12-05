# Kill test: burgers_1d_killtest_seed3

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-paper-lstsq, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 1.01e+04 | 1.05e+04 | 1.04 |
| 0.02 | 1.29e+05 | 1.26e+05 | 0.98 |
| 0.01 | 7.51e+05 | 7.34e+05 | 0.98 |
| 0.005 | 3.94e+06 | 3.9e+06 | 0.99 |

**Verdict at epsilon = 0.02: FAIL** (ratio 0.98).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
