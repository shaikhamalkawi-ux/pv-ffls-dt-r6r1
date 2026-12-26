# Reproducibility scope and provenance

| Component | Public status | Reproduction |
|---|---|---|
| Domain-independent exact solver | Full code, CLI, browser audit, tests | Offline; no source data |
| All three worked examples | Complete synthetic input CSV and full output JSON | Offline; no source data |
| La Réunion R11 experiment | Source links, exact original hashes, public aggregate summaries, intake, experiment and QA code | Obtain original v3 CSV files from DOI 10.5281/zenodo.7828879; verify bytes; run R11 scripts |
| Portugal R10 experiment | Pinned source and intake/experiment code, aggregate output and QA | Retrieve the source files using the existing R10 manifest; run R10 intake and experiment |
| Earlier Brazil, California, Nevada, PVDB, SolarMagix evidence | Existing public code, aggregate summaries, citation/source information where available | An exactly matching full historical replay additionally needs authorized original/private derived working inputs and prior preprocessing; not supplied or claimed as independently reproducible here |

The new package does not contain raw source records, private Drive IDs, private derived point/day/window ledgers, or the private research archive. Data citations and code license are distinct. The two La Réunion originals are sourced from Graillet et al., Data in Brief 46 (2023), 108723 (DOI 10.1016/j.dib.2022.108723), dataset v3 DOI 10.5281/zenodo.7828879 (CC BY 4.0). Their original hashes and source manifest remain in pinned R11. No independent new field-validation claims are made outside PV. The exact mathematical properties are tested, not extrapolated performance.

R11 scientific baseline GitHub commit: 5014c0fedec03e9b7a973058108b3fca02880f67. R11 conference PDF SHA-256: 76ae08da1972e22af2b0d0c64718ad89e9a48225e7e58b382ffefee7e4050405. DOI deposit intentionally deferred until paper acceptance.
