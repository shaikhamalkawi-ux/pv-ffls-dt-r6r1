# R08 — Robust transport of exact PV twin bounds
Research prototype by Ghassan Malkawi. Exact robust shift--dilation, joint deletion influence, and metering-aware chronological comparisons. Original code CC0 1.0 Universal (https://creativecommons.org/publicdomain/zero/1.0/); third-party source data and class files retain their original licenses.

## Explorer and evidence
[Decision explorer](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/r08.html)
The results tables are aggregate retrospective evidence. Metering cohorts are never pooled. SolarMagix guard is a repeated-date sensitivity. Nevada r=4 is a sensitivity, not a selected budget. No physically calibrated efficiency or future coverage guarantee is claimed.

## Code and reproducibility
Original code in code/. Python dependencies: numpy, pandas, scipy, matplotlib.
The public repository includes robust_repair.py and verification utilities; run the standalone exact tests as:
    python code/robust_repair.py
    python code/verify_stability.py
The full replay requires the private project package's inputs/ frozen vertices, derived daily files, and archived baseline ledger slices. With these supplied locally, run experiment.py, finalize.py and verify_actual.py. Source publishers: BR-PVGen v2 DOI 10.5281/zenodo.23739670, PVDAQ DOI 10.25984/1846021, SolarMagix v2 DOI 10.17632/4zgsckxpdy.2. Original input data and private derived ledgers are not redistributed here.
The numerical browser explorer uses floating-point arithmetic, whereas the Python reference performs rational arithmetic on represented decimal endpoints. Width caps are illustrative or user-specified, never certified service limits.
