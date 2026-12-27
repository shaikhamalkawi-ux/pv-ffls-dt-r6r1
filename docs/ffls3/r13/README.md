# ERIR R13 — engineer workbench
**Exact Robust Interval Repair** | Research implementation by Ghassan Malkawi and co-authors.

[Open the application](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/r13.html).
No account or install required. The workbench processes files locally in the browser. Previous R12 tutorial and mathematical reference remain [here](../r12).

## Quick start (non-mathematical)
1. Choose **Paired PV inverters** or **Any domain — fixed intervals**. Load the example, or download the matching CSV/Excel template and replace the rows with your own measurements.
2. In Excel, retain exactly the six columns. Use unique IDs as text (e.g. ISO dates), `cal` for previously observed commissioning rows and `test` for later held-out rows. Keep calibration first; verify actual chronology yourself. Use the same engineering units throughout. Save values, not formulas.
3. In PV mode enter paired DC/AC power sums across identical supported samples, in identical units; DC must be positive. The published vertices are fixed. Enter radius as a percent, not a fraction. In generic mode supply base lower/upper and measurement lower/upper in the same unit; bring your own base interval model. The method does not fit that base model.
4. Choose a fit target (guaranteed or possible) and exception budget smaller than calibration count. Set a threshold and width cap **before looking at test results**, or leave threshold blank for compatibility only. PV threshold uses %, width cap uses percentage points; generic units are the supplied units.
5. Click **Audit data**. Read status and decision independently. Download the HTML report (print/save to PDF), CSV summary, and exact JSON that includes the input rows, model, settings, exact fractions and all three comparison results.

**Guaranteed** means all states in the stated box fit the model; **Ambiguous** means some; **Impossible** means none. The strict nominal-envelope threshold decision is Above/Below only if both bounds are on the same side and width passes the cap; otherwise Abstain. Neither compatibility nor the rule establishes equipment health, causation, safety, meter accuracy, or predictive coverage.

### Real replay
`examples/reunion_daily_29.csv` contains the 28 previously fixed real commissioning-day summaries and first test day (2021-11-17). With G, r=1, radius 0.5%, threshold 95%, cap 3 pp, expected fit retains 27/28, shift −0.3811 pp, dilation 1.3504 pp; exact test result is Guaranteed, nominal 96.531%, repaired [95.174%, 98.389%], width 3.215 pp, therefore Abstain. The numeric values, timestamp and selections are inherited from R12; no new holdout score was selected. The second (recorded fully shaded) real case remains in the application's R12 walkthrough panel and R12 code.
Data: Graillet et al., La Réunion v3, [dataset DOI 10.5281/zenodo.7828879](https://doi.org/10.5281/zenodo.7828879), [article](https://doi.org/10.1016/j.dib.2022.108723), CC BY 4.0. These are derived power sums on matched supported samples, not integrated energy or redistributed raw readings. The generic example is synthetic; it is not independent validation.

### Python exact replay
From this directory:
```bash
python code/engineer_audit.py examples/reunion_daily_29.csv > output.json
```
Compare JSON with `examples/reunion_expected.json`. Original `code/erir.py` is byte-identical to R12. To change settings use `--help`; unlike the browser, this minimal CLI accepts CSV (Excel can save CSV). Python standard library only for the replay.
To rebuild the HTML locally from the repository, run `python code/build.py ../r12.html ../r13.html` from this directory. The published HTML is self-contained and does not require CDN libraries.

### Excel and CSV boundaries
Microsoft Excel .xlsx, CSV UTF-8 (comma-separated, quoted values supported), first visible sheet named Inputs or first visible sheet, columns A–F; max 1000 data rows / 5 MB compressed. Modern browsers support raw DEFLATE; the app-generated Excel template also uses stored entries. Legacy .xls, encrypted/macro workbooks, formulas, error cells, multiple data sheets and Excel date-serial interpretation are not supported. Use text IDs and decimal values; Excel numeric storage can round high-precision decimal strings, so preserve exact decimals as text for bit-for-bit replay. The XLSX parser is intentionally restricted rather than a general spreadsheet engine. Use the exact JSON for audit retention; CSV display output is rounded. The application only verifies input order and cannot certify chronology from arbitrary IDs.
No raw restricted historical data are included. Original R13 software is CC0; the source-derived public sample remains CC BY 4.0. Cite the paper when accepted; DOI registration for the code is deferred until conference acceptance.

### Verification
Optional developer test (Node 22+ and Python, install `xml-js` and `openpyxl` solely for the test adapter):
```bash
python code/prepare_test_fixtures.py
node code/test_r13.cjs
```
The test checks Python/JS exact equality, both R12 fit values, validation, independence of holdout from calibration, decisions, CSV quoting, native ZIP support, formula rejection, and XLSX interoperability with openpyxl. The test XML DOM adapter is not a browser; the application uses the native browser DOM.

