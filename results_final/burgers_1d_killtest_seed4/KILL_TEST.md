# Kill test: burgers_1d_killtest_seed4

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-paper-lstsq, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 1.2e+04 | 1.21e+04 | 1.00 |
| 0.02 | 1.42e+05 | 1.47e+05 | 1.03 |
| 0.01 | 1.05e+06 | 1.06e+06 | 1.01 |
| 0.005 | 4.25e+06 | 4.29e+06 | 1.01 |

**Verdict at epsilon = 0.02: FAIL** (ratio 1.03).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
