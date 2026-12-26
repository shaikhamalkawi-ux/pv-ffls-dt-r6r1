# Robust Calibration of Fully Fuzzy Photovoltaic Digital Twins: Exact Repair and Metering-Aware Validation

Conference release R09: the single manuscript contains the essential theory, proof, verification evidence, matched results, uncertainty, and an operational decision example. This companion repository contains reusable software and technical reproducibility notes, not a submission supplement. The scientific baseline and numerical files are the unchanged R08 archive. No previous experiment was rerun for the conference release.

## Evidence and code
- [Original exact Python implementation and reproducibility instructions](../r08/README.md)
- [All aggregate comparator outcomes](../r08/summary.csv)
- [Equal-plant summaries](../r08/macro_summary.csv)
- [Paired calendar-block bootstrap](../r08/paired_block_bootstrap.csv)
- [Width-cap decision sensitivities](../r08/policy_sensitivity.csv)
- [Observed-window independent oracle](../r08/actual_qa.json)
- [Width perturbation verification](../r08/stability_qa.json)
- [Conference decision explorer](https://shaikhamalkawi-ux.github.io/pv-ffls-dt-r6r1/ffls3/r09.html)

## Reproduction details
The five primary metering cohorts contain 585 held-site Brazilian days, 14,563 California pair-days, 125 Nevada pair-days, 480 corrected PVDB pair-days, and 557 SolarMagix pair-days. The additional SolarMagix guard repeats the same 557 test dates and is not added to the primary total. California represents 11 disjoint pairs in one plant; the eight held Brazilian site records are outside the 42-site model development group. Nevada uses separately recorded DC and AC power in hectowatts; California multiplies separately averaged voltage and current, SolarMagix uses string-derived DC, and the corrected PVDB unit/derivation mapping remains unresolved. These distinct metering boundaries are never pooled.

The fixed window is the first 28 eligible commissioning days. For each monthly window, use the most recent 28 eligible days strictly before the test month. The primary exception budget is one; two and four are sensitivities. An ordered-prefix heap computes the lexicographic minimum (dilation, absolute shift, signed shift), with exact rational arithmetic on represented decimal endpoints. The browser explorer uses floating point, not the exact oracle. The full-repair joint deletion influence is the sum of absolute shift change and dilation reduction.

CQR fits affine quantiles 0.05 and 0.95 by pinball linear programming on the first 14 days using normalized inverse mean supported DC load. Sort crossed endpoints; the maximum nonnegative miss on the next 14 days is added symmetrically. The past-only selector compares frozen, full, and one-exception repairs on the next 14 days; ties favor frozen, then full, then robust. Refit the chosen method on all 28 days. Neither selector nor budget uses the tested dates. Retrospective design and temporal dependence preclude prospective coverage claims.

The interval score is width plus two divided by alpha times the positive misses; alpha = 0.05, 0.1, 0.2. The synchronized bootstrap uses disjoint 7-, 14-, and 28-calendar-day blocks starting from the earliest test date, resamples occupied blocks jointly across same-date pair records (2,000 replicates; seed 1729), and divides paired-difference sums by resampled row counts. Percentile ranges are conditional on the recorded cohort, not independent-site population confidence intervals. Equal-plant summaries and penalty sensitivity are linked above.

The width-capped decision issues ABOVE if the lower endpoint exceeds the threshold, BELOW if the upper endpoint is below it, and ABSTAIN otherwise (including a width over the cap). The archived policy sensitivity uses the commissioning median threshold with caps 1, 3, and 5 percentage points. 354 sensitivity records are supplied. These are proxy-threshold decisions, not service-fault outcomes or certified physical limits.

## Verification and data boundary
1,200 small rational interval sets; 6,612 budget cases and 6,612 deletion checks; 2,738 width perturbation checks; 677 windows (including the guard); 2,031 observed robust certificates and 18,956 observed deletion rows; 168,670 new prediction rows; 322,192 date-aligned rows including archived comparators. Independent score comparison maximum error 4.55e-13 at each alpha. These are carried forward, verified evidence from the locked R08 computational release. No private derived inputs, raw source archives, or individual test ledgers are uploaded.

Access original publisher data through BR-PVGen v2 (10.5281/zenodo.23739670), PVDAQ (10.25984/1846021), SolarMagix v2 (10.17632/4zgsckxpdy.2), and NIST (10.18434/M3S67G; earlier geometry). Source licenses continue to apply. Code and aggregate evidence remain in the R08 directory; the private complete archive preserves the matched inputs for controlled replay. Original project code is CC0 1.0 Universal. 
