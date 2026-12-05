# Kill test: burgers_1d_killtest_seed2

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-paper-lstsq, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 1.05e+04 | 1.03e+04 | 0.98 |
| 0.02 | 1.35e+05 | 1.34e+05 | 0.99 |
| 0.01 | 9.49e+05 | 9.46e+05 | 1.00 |
| 0.005 | 4.52e+06 | 4.46e+06 | 0.99 |

**Verdict at epsilon = 0.02: FAIL** (ratio 0.99).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
