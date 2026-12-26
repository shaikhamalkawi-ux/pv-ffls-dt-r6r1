# Frozen R11 extension protocol
Before reading paired outcomes: use source-pinned inverter 1/2 nominal timestamp matches;
finite Ia, Va and Pg; DC = same-timestamp Ia times Va in kW; positive current and voltage
and DC >=0.2 kW per inverter; retain signed AC. Do not imply calibrated simultaneous
measurements or exact energy integration. Require >=600 common observations/day,
>=120 per non-overlapping half-hour; aggregate by sums of supported sample powers.
First 28 eligible days calibrate frozen geometry, full repair and r=1 point/P/G
at relative channel box radius 0.005; include inherited radius sensitivity 0.0025/0.01
and local range/local-loss comparators. Fixed and past-28-day rolling on identical daily
test dates; half-hour transport is an explicit cross-scale stress using fixed daily
parameters, not newly fitted. Label is not used in filtering, calibration, budget
choice, or interval scoring; after prediction report all-zero, all-positive, mixed,
unknown labels separately, conditional on eligible support. Report total count, coverage,
mean width and interval score, guaranteed/ambiguous/impossible counts; distinguish
association from detection; do not claim no-imposed-shading means healthy. Compute
fixed half-hour all-shaded vs all-zero difference in impossible-rate by calendar-day
cluster bootstrap (2,000 draws, descriptive; no independent-window inference).
No new experiments on the historical cohorts.
