# Kill test: burgers_1d_killtest_pilot

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-paper-lstsq, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 9.98e+03 | 1.05e+04 | 1.05 |
| 0.02 | 1.26e+05 | 1.27e+05 | 1.01 |
| 0.01 | 6.24e+05 | 6.19e+05 | 0.99 |
| 0.005 | 3.82e+06 | 3.74e+06 | 0.98 |

**Verdict at epsilon = 0.02: FAIL** (ratio 1.01).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
