# Kill test: smoke

Candidate: **AIQT-R(pair+ext)**; baselines: FSR-paper, FSR-diff; pass bar: 1.5x fewer shots.

| target error | candidate shots | best baseline shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 6.7e+03 | 6.19e+03 | 0.92 |
| 0.02 | not reached | not reached | 0.00 |

**Verdict at epsilon = 0.05: FAIL** (ratio 0.92).

Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot').
