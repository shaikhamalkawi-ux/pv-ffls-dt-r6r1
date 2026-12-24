# When Can a PV Digital Twin Certify Growth?
FFLS3 R01 • 25 December 2026 • conference research code

[Open the calculator](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/)

Run python audit.py then python verify.py with Python 3.9+ in this folder. The second script checks all 330 pair/radius classifications and interval widths against rational arithmetic. Run python plot.py with Matplotlib 3.7+ for the figure. Open index.html offline to use the embedded copy of the same data.

EIA Electric Power Monthly Table 1.1.A, 22 December 2026 release, January 2024 through October 2026. Columns in GWh are utility PV, estimated small-scale PV and estimated total PV. 2026 is preliminary. The live table changes.
https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_1_01_a

PVDAQ 2107 (doi:10.25984/1846021) uses only four triangles from the R6R15 supplement to Closure-Preserving Fuzzy Data Admission for AI-Ready PV Digital Twins. Original project at repository root.

Scenario radii describe input uncertainty only. The two pure factors are fitted parameters. Do not use them as category forecasts. The calculator uses floating point and a rounded default EIA share. Use verify.py for exact decisions at the training mean.

CC0 1.0 applies to original code in this directory only. Source datasets retain their own terms.
