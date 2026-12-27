# Exact Robust Interval Repair — R12: two real worked examples

This is the teaching/engineering companion to the 8-page R12 conference manuscript. The R11 mathematical solver, fitted vertices, 28-day commissioning protocol, retrospective experiments and aggregate results are unchanged. R12 adds two reproducible cases from the public La Réunion data and a guided application.

**[Open the R12 app](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/r12.html)** · [Pinned R11 full replay instructions and code](https://github.com/shaikhamalkawi-ux/pv-ffls-dt-r6r1/tree/5014c0fedec03e9b7a973058108b3fca02880f67/docs/ffls3/r11) · [Domain-independent ERIR Toolkit v1.0.0](https://github.com/shaikhamalkawi-ux/pv-ffls-dt-r6r1/tree/4f78814398ededa48f5bb4a1edd6deea69199dcc/docs/ffls3/erir-v1.0.0).

## Run the examples, no original download or third-party libraries required
```sh
python code/worked_examples.py
```
- The minimal fixture contains exact point and guaranteed constraints for the same 28 calibration days, the frozen vertices, and two **source-derived aggregate tuples**, not raw records or private input ledgers.
- The solver computes the canonical offset and minimum dilation for r=1. The two test cases are strictly after calibration; the second is selected by recorded shading label and time, not by a method's result. The script independently re-evaluates the actual joint measurement box from the sums and checks exact subset enumeration.
- `worked_examples_expected.json` contains the exact Python output, including baseline, point, and guaranteed repair. `worked_examples_provenance_qa.json` records comparisons against six R11 archived ledger entries and two archived calibration certificates.
- Case 1: 17 Nov 2021, first eligible test day, 6,718 matched samples. Case 2: 8 Feb 2022 11:30, first subsequent fully shaded half-hour, 360 samples. Calibration ended 16 Nov 2021. The 0.5% channel-radius and 3 pp width-cap scenarios are illustrative, not calibrated meter specifications.
- The exact Python and browser implementations agree on all fields. A DOM-stub test runs with `node code/test_worked_dom.cjs ../r12.html`. The optional real browser test uses Playwright and installed Chromium: `CHROMIUM_EXECUTABLE=/path/to/chromium node code/test_worked_app.cjs ../r12.html`. To regenerate the app, `python code/build_r12_app.py ../r11.html` from a checkout where the R11 HTML is available; the build writes to a sibling public/ directory (see script).
- `derive_worked_examples.py /path/to/extracted/R11_archive` regenerates the minimal fixture from authorized R11 aggregated inputs and checks the archived ledger. Original input hashes are recorded; see the R11 pinned intake code and source manifest for rebuilding from the source files. Full earlier private historical inputs are not distributed here.

### Provenance, terms and interpretation
Graillet, Lebreton, Tang, Kbidi, Jegado, Damour and Benne, *Data in Brief* 46 (2023) 108723, [article DOI](https://doi.org/10.1016/j.dib.2022.108723); [published dataset v3](https://doi.org/10.5281/zenodo.7828879), CC BY 4.0. The fixture is an attributed adaptation: common-support power sums, signed constraints, and two derived examples. These sums are not integrated energy; source shading labels do not certify general operating health or meter accuracy. Data/derived fixture: CC BY 4.0; original code: CC0-1.0. No raw files, private Drive links or private historical datasets included.

Compatibility is not fault classification, a probability, or a future-coverage guarantee. The second case illustrates why independent power and irradiance references matter. Zenodo deposit/DOI for ERIR is intentionally deferred until conference acceptance.
