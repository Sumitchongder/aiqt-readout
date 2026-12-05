# Kill test: advdiff_1d

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-paper-lstsq, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 1.44e+04 | 1.45e+04 | 1.01 |
| 0.02 | 1.17e+05 | 1.15e+05 | 0.98 |
| 0.01 | 5.09e+05 | 5.09e+05 | 1.00 |
| 0.005 | 2.71e+06 | 2.67e+06 | 0.99 |

**Verdict at epsilon = 0.01: FAIL** (ratio 1.00).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
