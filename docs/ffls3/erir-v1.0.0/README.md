# ERIR Toolkit v1.0.0 — exact robust interval repair

A portable, domain-independent reference implementation of **Exact Robust Interval Repair (ERIR)** from the R11 conference research: *Exact Robust Interval Repair under Measurement Uncertainty: Fuzzy Photovoltaic Digital Twin Validation*.

## What is reusable?

The original R11 rational solver is preserved byte-for-byte (`src/erir_toolkit/core.py`). Given fixed base intervals [L,U] and uncertain measurements [yl,yu], compute a common shift s and minimal nonnegative dilation w, allowing at most r exceptions in calibration. The solver minimizes dilation, then absolute offset, then signed offset. Evaluate a disjoint holdout without refitting. The possible and guaranteed endpoint pairs are (yl−U, yu−L) and (yu−U, yl−L). The guaranteed constraint may have reversed endpoints before repair.

- **Guaranteed:** the entire measurement interval is contained by [L+s−w,U+s+w].
- **Ambiguous:** there is nonempty overlap, but not full containment.
- **Impossible:** the intervals are disjoint.

Use common units and a scientifically justified calibration/holdout split; ID uniqueness is only an administrative check, not a test of sample independence. Calibrate with a budget fixed before reviewing holdout. This is a deterministic compatibility certificate, not a calibrated probability, measurement truth, or fault-detection classifier. PV's coupled-share box is a specialized original function, not needed for generic fixed-envelope examples.

## Run, offline (Python 3.10+, standard library only)

Clone the repository and enter `docs/ffls3/erir-v1.0.0`. From that directory:

```bash
# Optional install in a virtual environment (local build; setuptools >=77).
python -m pip install --no-deps --no-build-isolation .
# OR use the source directly, without installation:
PYTHONPATH=src python -m erir_toolkit \
  --calibration examples/water_flow/calibration.csv \
  --holdout examples/water_flow/holdout.csv \
  --budget 1 --mode guaranteed \
  --json-output audit.json --csv-output audit.csv
```

PowerShell equivalent for the non-install path: `$env:PYTHONPATH='src'; python -m erir_toolkit --help`.

CSV header (unquoted decimal numeric values; safe IDs unique across both sets):
```csv
id,base_lower,base_upper,measurement_lower,measurement_upper
cal-01,1.0,2.0,1.2,1.8
```
Use finite decimals with ordered base and measurement endpoints. The result contains exact fractions, per-row repaired endpoints and status, plus calibration and holdout summaries. No source rows are uploaded by the browser app.

## Worked, synthetic examples
These **are not measured field data or new scientific experiments**. They demonstrate how to adapt the same method to different phenomena. Six calibration and five testing intervals per example, distinct IDs, intentional incompatible calibration case, fixed budget 1.

| Fixture | Units | Exact shift | Exact dilation | Calibration retained | Holdout guaranteed / ambiguous / impossible |
|---|---|---:|---:|---:|---|
| Manufacturing pressure | kPa | 15 | 0 | 5/6 | 2 / 1 / 2 |
| Water flow | L/min | 1/2 | 2/5 | 5/6 | 3 / 1 / 1 |
| Numerical residual | dimensionless | 7/200 | 3/200 | 5/6 | 2 / 2 / 1 |

See `examples/`, `evidence/fixture_results.json`, and the [interactive browser explorer](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/r11.html).

## Verification
```bash
PYTHONPATH=src python -m unittest discover -s tests -v
node tests/test_parity.cjs
python web/build_app.py
node tests/test_app.cjs web/r11.html
```
The unit suite checks 240 exhaustive subset-oracle comparisons and 240 positive-unit-scaling checks; 18 fixture/mode/budget combinations compare the entire output between Python and JavaScript, with direct interval-containment checks and holdout-independence tests. Verification is computational correctness, not field validation. `web/r11_base.html` has the prior public R11 app and its aggregate evidence. `web/r11.html` is the updated explorer.

## Scientific baseline and reproducibility
The conference manuscript, R11 scientific results, and R10 historical evidence were not changed or rerun. The R11 scientific code is pinned at [5014c0f](https://github.com/shaikhamalkawi-ux/pv-ffls-dt-r6r1/tree/5014c0fedec03e9b7a973058108b3fca02880f67/docs/ffls3/r11). See [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for public and restricted evidence boundaries. No private raw inverter records or private derived per-reading or day/window inputs have been added to this package.

## Citation
Please cite the software version using [CITATION.cff](CITATION.cff) and the associated paper once published. The DOI is **not yet issued**; Zenodo deposit is deferred until conference acceptance. Use the verified GitHub release/commit as the version reference in the meantime. The supplied `.zenodo.json` is metadata preparation only, not a deposition or DOI claim.

Original code and synthetic fixtures: CC0-1.0. The prior third-party source datasets retain their own terms and attribution. The toolkit is provided without warranties.
