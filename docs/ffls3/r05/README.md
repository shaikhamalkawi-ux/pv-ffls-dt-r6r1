# FFLS3 R05 — minimum transport repair
Date: 26 December 2026. Project 131c FFLS3 Ahmed_PV. R04 is preserved, including its original geometry and raw Brazil source archive.
R05 is retrospective: eight original held sites, 585 original test days, no test outcome used for local calibration. We reuse the archived polygon and compare six methods at budgets 7/14/28/56. The inputs are archived derived values, not a rerun of R04. Source: BR-PVGen v2, DOI 10.5281/zenodo.23739670 (CC BY 4.0, de Jesus, Ferreira, de Aguiar). Previous pipeline source code included for original data replay. NIST and R04 original details remain in the preserved R04 release.
## Run
From the complete package root:
```
python code/transport.py --states release/brazil_daily_states.csv --polygons release/brazil_fit_audit.json --archive release/R04_frozen_joint_585.csv --out replay
python code/verify_transport.py replay
```
Use Python 3.12, pandas, scipy, numpy (environment.json). The filtered archive has precisely 585 rows (primary/daily/frozen/joint/0.90). The stored polygon is the prior R04 fit; no new original-data fit needed. The same method can be reconstructed from the R04 original source intake/evaluation files and source archive. The public GitHub publishes code and summary, not raw source files. Source archive: https://doi.org/10.5281/zenodo.23739670 ; R04 preserved.
Primary result: 0/585 frozen joint covered, 432/585 minimum repair, 490/585 local loss. Minimum repair is an exact commissioning diagnosis and does not outperform local loss. Median threshold is a retrospective operational-regime contrast, not fault ground truth.
## Files
Main+supplement PDF, Overleaf source, app, code, derived R04 states/polygon, raw-source manifest, daily method ledger, site and aggregate summaries, independent mathematical audit. Each release is immutable; use R06 for a subsequent external-source and rolling experiment.
