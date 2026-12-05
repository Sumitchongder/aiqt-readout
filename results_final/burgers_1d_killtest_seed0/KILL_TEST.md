# Kill test: burgers_1d_killtest_seed0

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-paper-lstsq, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 1.09e+04 | 1.11e+04 | 1.02 |
| 0.02 | 1.25e+05 | 1.25e+05 | 1.00 |
| 0.01 | 7.04e+05 | 7.13e+05 | 1.01 |
| 0.005 | 3.85e+06 | 3.83e+06 | 0.99 |

**Verdict at epsilon = 0.02: FAIL** (ratio 1.00).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
