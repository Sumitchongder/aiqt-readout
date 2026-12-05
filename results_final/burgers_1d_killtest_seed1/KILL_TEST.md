# Kill test: burgers_1d_killtest_seed1

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-paper-lstsq, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 1.16e+04 | 1.14e+04 | 0.98 |
| 0.02 | 1.38e+05 | 1.39e+05 | 1.01 |
| 0.01 | 1.03e+06 | 1.02e+06 | 0.99 |
| 0.005 | 4.16e+06 | 4.11e+06 | 0.99 |

**Verdict at epsilon = 0.02: FAIL** (ratio 1.01).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
