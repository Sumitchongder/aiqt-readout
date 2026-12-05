# Kill test: burgers_1d_n10

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-paper-lstsq, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 1.08e+04 | 1.11e+04 | 1.03 |
| 0.02 | 1.23e+05 | 1.25e+05 | 1.02 |
| 0.01 | 7.02e+05 | 8.68e+05 | 1.24 |
| 0.005 | 3.86e+06 | 3.82e+06 | 0.99 |

**Verdict at epsilon = 0.02: FAIL** (ratio 1.02).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
