# FFLS3 R07 — Metering-aware transport of exact photovoltaic twin bounds
**Release 2026-12-26.** New-source-only experiments. R04/R05/R06 fitted geometry, raw inputs and prior results were not rerun or overwritten.
## New cohorts
- Nevada, PVDAQ 1278, 181 source-day CSVs, Jan-Jun 2013, distinct recorded AC/DC power channels (hectowatt): 125 later test days.
- PVDAQ PVDB systems 14500/14502, corrected native annual 2014 files, 480 test pair-days, two nearby different plants. Source unit/derivation traceability unverified: recorded-power-channel sensitivity, not direct-meter truth.
- SolarMagix v2 (Mendeley DOI 10.17632/4zgsckxpdy.2; Daskalov et al., Data in Brief, doi:10.1016/j.dib.2026.112830): 557 test pair-days, 13 pairs, 4 eligible stations, DC derived from summed string VI. One post-intake capacity-guard sensitivity removes one extreme slot, preserving every test date.
- PVDAQ DOI 10.25984/1846021. Access URLs and cryptographic hashes in source manifest; original datasets retain their own terms. No raw data copied to the public repository.
## Reproduce
Python 3.12, pandas, numpy, scipy. Unpack complete release with directory R07 (or from repo reconstruct its code/ and release/ hierarchy); source archive goes under R07/raw. Unpack the SolarMagix publisher ZIP wrapper into R07/raw. Then:
```sh
python R07/code/acquire_pvdaq.py 1278 2013 1 6 # optional: acquire official sources again
python R07/code/intake_pvdaq_r07.py direct R07/raw/pvdaq_1278 R07/results/direct
python R07/code/intake_pvdaq_r07.py pvdb R07/raw R07/results/pvdb
python R07/code/intake_solar.py R07/raw/SolarMagix_V2_DownloadAll_PUBLISHER.zip R07/results/solarmagix
python R07/code/run_r07.py R07
python R07/code/intake_solar.py R07/raw/SolarMagix_V2_DownloadAll_PUBLISHER.zip R07/results/solarmagix_guard guard
PYTHONPATH=R07/code python R07/code/run_guard.py R07
python R07/code/influence_certificate.py R07
python R07/code/verify_r07.py R07
node R07/release/test_app_r07.mjs
```
No completeness or future calibration claims from retrospective telemetry. Local power loss and minimum repair comparison depends on site; the direct tagged source reverses the previous fixed-calibration advantage.
