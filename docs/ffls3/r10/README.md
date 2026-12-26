# Exact Robust Interval Repair under Measurement Uncertainty: Fuzzy Photovoltaic Digital Twin Validation
R10 / ERIR. Original solver and code: Ghassan Malkawi and coauthors. Public code and aggregates, not submitted paper or raw data. 
- `code/erir.py`: exact rational signed-constraint solver, generic interval observation API, joint channel box, three-way classification.
- `code/example.py`: model-agnostic worked example. `code/erir.m`: MATLAB double-precision reference (not tested with MATLAB in R10).
- `code/verify_erir.py`: independently enumerated signed-budget optima and LP-based joint-box checks.
- `code/intake_portugal.py`: downloads 18 public source CSVs from a pinned 2025 inverter archive, verifies Git blob hashes, constructs the nine paired daily records. Virtual pairs are region-matched, not asserted co-located.
- `code/run_portugal.py`: fixed/rolling replay, point and scenario repair, local, CQR, EnbPI-style and SPCI-style comparisons; `code/verify_actual.py`: independent actual-window certificate and score checks.
- `inputs/portugal_source_manifest.json` and `inputs/frozen_vertices.json`: source identity and inherited aggregate vertices; no raw inverter files are redistributed.
- `results/`: aggregate results and executable QA; original prior release remains at [R09](../r09).
- `code/colab_erir.ipynb`: Colab launcher. Local Python execution verified; Colab and MATLAB runtime not verified.
- [Interactive app](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/r10.html) — exact generic decimal solver plus independent Portugal evidence.

## Reproduce
From `docs/ffls3/r10/code`:
```sh
python -m pip install -r requirements.txt
python example.py
python verify_erir.py
python intake_portugal.py
python run_portugal.py
python verify_actual.py
```
The Portuguese source repository is Ricardo de Jesus Vicente Tavares, INESC-ID / Instituto Superior Técnico, https://github.com/ricardo1512/pv-digital-twin-classification-prediction, pinned commit 02737cd20164421a848645b9b85f8c7e849f09fb. Its README identifies real inverter measurements and a separate synthetic training corpus; only files in Inverters/ were analyzed. See individual source hashes and dates in the manifest. Source dataset rights and provenance remain those of their respective owners. Original ERIR code is CC0; third-party source files are not relicensed.

Run `node test_web.cjs` from `code/` to check the browser script with a DOM stub; the ERIR web solver also passed 300 exact JS/Python comparisons.

## Claim boundary
At specified hypothetical relative channel radii, guaranteed/possible status is exact over the represented box. It is not a calibrated meter-error guarantee or a probabilistic future-coverage statement. Negative AC and >1 recorded ratios at two regions are flagged and retained. No verified fault labels were available. Overall results are all cases; the seven-region no-flag sensitivity is descriptive, not a new test split. Baselines are small-window adaptations, not exact original EnbPI/SPCI algorithm replications. All tests are chronological retrospective.
