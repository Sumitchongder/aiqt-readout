# Manuscript

Target journal: Quantum Science and Technology (IOP). Preprint: arXiv quant-ph.

## Build

```bash
cd paper
python make_figures.py      # data/ -> figures/*.pdf|png, numbers.tex, tab_shots.tex, tab_gates.tex
latexmk -pdf main.tex       # needs revtex4-2 and quantikz (TeX Live: texlive-publishers, texlive-pictures)
```

Every number in the text is a macro from `numbers.tex`, and the tables are generated
too. Do not type numbers into `main.tex` by hand. To change a number, regenerate it from `data/`.

## Inputs

- `data/hpc/<config>/`: benchmark.json/csv, REPORT.md, KILL_TEST.md and provenance.json for each HPC run, plus the 5-seed summary.
- `data/qpu/<backend>/`: job.json, summary.json, raw.json, shots.npz (every shot) and REPORT_QPU.md.

## arXiv

`arxiv_metadata.txt` has the title, abstract (plain text, < 1920 characters), comments and categories.
The source zip contains main.tex, main.bbl, numbers.tex, tab_*.tex and figures/*.pdf only.
Fig. 1 is pre-compiled from `fig1_circuits.tex` (standalone + quantikz), so arXiv does not depend on
its quantikz version. The supplementary estimator run (FSR2 sign criterion) is in `data/supp/`
(configs `configs/*_fsr2.yaml`, run with `aiqtr bench <config>`).

References were checked on 2026-12-05 against arXiv/publisher records (`checked` field in refs.bib).
