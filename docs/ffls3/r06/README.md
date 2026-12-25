# FFLS3 R06 — external source transfer and monthly recalibration
Date: 26 December 2026. Project 131c FFLS3 Ahmed_PV. R05 is preserved independently.
## New data
NREL/OEDI PVDAQ system 2107 electrical v1 file, DOI 10.25984/1846021: https://data.openei.org/submissions/4568 ; CC BY 4.0 attribution Deline et al. The exact recovered source is 438569899 bytes, SHA-256 b85a74a334d8a3a62e398abb673d3a5abd25631aced657d36259cd5e84a9dffc. The metadata is included, along with source/metric map and manifest. The raw file is preserved in user's existing original source archive, not duplicated or mirrored on GitHub. System data reference: PVDAQ CSV data lake via publisher landing page; original filename 2107_electrical_data_v1.csv. Reassemble parts in numeric 001...012 order. The source previously served a different user project; it is an independent installation/source relative to the frozen Brazilian model, not a novel field collection.
The DC proxy is product of separately averaged voltage and current, not directly measured true DC power; no clipping/efficiency certification. 24 inverters in metadata, inverter 05 voltage absent; 22 selected devices, 11 same-site disjoint pairs; 632952 raw rows; 14563 2020–23 test pair-days. One-time first 28 eligible commissioning days from 2019; matched budgets 7/14/28/56; exploratory monthly 28-day lookback uses only earlier outcomes. No fault labels or independent metrology, no row-independent inference.
## Replay
From package root:
```
python code/intake_pvdaq.py /path/to/2107_electrical_data_v1.csv release/pvdaq2107_metadata.json replay_ca
python code/transport.py --source replay_ca/daily.csv --polygons release/brazil_fit_audit.json --out replay_ca
python code/transport.py --states release/brazil_daily_states.csv --polygons release/brazil_fit_audit.json --archive release/R04_frozen_joint_585.csv --out replay_br
python code/rolling.py release/brazil_fit_audit.json release/brazil_daily_states.csv replay_br replay_ca/daily.csv replay_ca
python code/verify_transport.py replay_ca
python code/verify_transport.py replay_br
python code/verify_pvdaq.py /path/to/2107_electrical_data_v1.csv replay_ca
python code/rolling_audit.py replay_ca replay_ca/ledger.csv
python code/rolling_audit.py replay_br replay_br/ledger.csv
```
For derived-input replay without redownloading raw, use results/daily.csv in the transport and rolling commands. Do not treat that as independent raw acquisition. Source audit and independent four-date raw replay are preserved. The original R04 input is included as derived states, not original raw source.
## Findings
One-time minimum repair Brazil 432/585; California 14169/14563 but width 8.56 pp and no issued decisions at commissioning-median threshold. Monthly local-loss coverage Brazil 533/585, California 13256/14563; widths 0.47 and 2.07 pp. Exploratory monthly refresh improves local loss scores across all four California years and 10/11 pairs, but does not establish population coverage.
GitHub public code/summary and application: https://github.com/shaikhamalkawi-ux/pv-ffls-dt-r6r1/tree/main/docs/ffls3 ; https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/r06.html.
