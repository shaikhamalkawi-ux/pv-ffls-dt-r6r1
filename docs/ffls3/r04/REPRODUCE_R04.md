# FFLS3 R04 — independent site transfer
Data: BR-PVGen v2, de Jesus, Ferreira and de Aguiar, DOI 10.5281/zenodo.23739670, CC BY 4.0; associated IEEE Access descriptor DOI 10.1109/ACCESS.2026.3744444. The source archives are downloadable separately; this repository publishes code and aggregate evidence, not raw series. Existing METER work used the same dataset for the different AC-only peer decision.

Python 3.12; install numpy==2.3.5, pandas==2.2.3, scipy==1.17.0, matplotlib==3.10.8. Place publisher inverter and meteorological ZIPs, plus BR-PVGen_inverter_manifest.json (provided in package), in SRC. Weather MD5 7c20c037074734f426d79a4e3f0db0bf; inverter MD5 fbdb7cdb328a3e6ffb470f95bc56bcf4. Check CRC using unzip -t or Python ZipFile.testzip. No raw source from Qatar.

Run:
    python intake_r04.py SRC weather
    python evaluate_r04.py weather
    python audit_r04.py weather
    python interval_quality_r04.py weather
    python raw_sample_check.py SRC weather
    python intake_r04.py SRC dc_only --dc-only
    python evaluate_r04.py dc_only --dc-only
    python audit_r04.py dc_only
    python interval_quality_r04.py dc_only
    python raw_sample_check.py SRC dc_only --dc-only

The exact fractional and linear geometry is inherited and independently checked by the NIST R03 code/LP oracle. Site hash split, calendar and gate protocol are in R04_Research_Protocol.md and the DC-only addendum. The weather cohort and DC-only cohort overlap. The source flags do not support a strict explicit-false cohort; primary uses positive count and no explicit true flag. The source schema differs across sites. The source manifests record actual weather row count rather than the README headline. The threshold diagnostic based on development-calibration quantiles is exploratory, added after the primary threshold showed all-ABOVE labels. This is not evidence of fault diagnosis, universal prediction validity, or deployed performance.

The result is a recorded-site transfer failure: all primary 0.90 classifications are correct, yet the frozen joint intervals cover zero days in both cohorts. Local refit is separate and does not establish zero-shot transport. See R04_primary_summary.csv for the result by method, cohort, and calibration mode. Full private Drive release includes all period/threshold ledgers, local source rows, code, paper and supplementary materials. R03 remains unchanged.
