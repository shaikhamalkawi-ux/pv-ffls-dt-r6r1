# When Can a PV Digital Twin Certify a Ratio?
FFLS3 R02 | 25 December 2026 | Manuscript companion (not submitted).

**Latest conference companion: [R12: two real La Réunion worked examples](r12/README.md) · [Guided application](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/r12.html) · [ERIR Toolkit v1.0.0](erir-v1.0.0/README.md).**

The original R02 reproduction instructions follow unchanged.

[Interactive calculator](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/)

## Reproduce
Python 3.10+, pandas (2+), numpy, scipy, matplotlib. Run from this directory:
- `python audit.py && python verify.py` — inherited EIA/PVDAQ two-row audit (330 classifications).
- `python nist_poly.py && python nist_extra.py` — exact rational multi-row compatibility polygons, scenario and holdout tests, independent HiGHS LP checks and minimum feasible radius.
- `python nist_plot.py` — NIST temporal figure.
- `python nist_extract.py /path/to/raw` — rebuild NIST daily and monthly common-support records from files named `canopy15.zip`, `ground15.zip`, `canopy16.zip`, `ground16.zip`. Original archives have publisher names `Canopy-2015.zip`, `Ground-2015.zip`, `Canopy-2016.zip`, `Ground-2016.zip`. Hashes are pinned in the extractor and intake JSON. Data source: [NIST Campus Photovoltaic (PV) Arrays and Weather Station Data Sets](https://doi.org/10.18434/M3S67G); documentation [Boyd 2017](https://doi.org/10.6028/jres.122.040). Files were obtained from an existing verified copy of the public source. Original NIST license/terms: https://www.nist.gov/open/license. No raw ZIPs or private-drive links are redistributed here.
- `node app_test.js` — floating point UI polygon parity with exact audit JSON.

`nist_daily.csv` and `nist_monthly.csv`: DC/AC sums in integer micro-kW-minute on matched operating support, plus retained minute counts and admission flags. To estimate kWh divide sums by 60,000,000. No imputation; both AC channels >=5 kW, both DC nonnegative, all four finite and <=520 kW. At least 60 minutes/day, 5 days/month. Ratios are on restricted support, not performance compliance or annual energy. The assumed coefficient box [0,1] and radii are modeling choices, not errors calibrated to instruments. No likelihood or predictive guarantee is implied. 2015 calibration; 2016 holdout. All response radii are reported, including infeasible cases. Daily coverage and incorrect decisions qualify the model's limitations.

EIA Electric Power Monthly Table 1.1.A, 22 December 2026 release, January 2024 through October 2026. GWh, preliminary 2026 data. https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_1_01_a
PVDAQ 2107 (doi:10.25984/1846021) uses four triangles from the original R6R15 supplement, not raw PVDAQ reconstruction. Original project repository root is preserved.

CC0 1.0 applies to original code only. Source datasets retain their source terms. All publication attribution and source references are in the manuscript.
