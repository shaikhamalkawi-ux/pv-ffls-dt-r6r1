# Exact Robust Interval Repair — R11
Python reference, exact rational certificate, source-pinned La Réunion external replay, and aggregate validation. R11 extends the untouched R10 implementation and Portuguese results. The underlying FFLS vertices were frozen before external evaluation. Original data: Graillet et al., Data in Brief 46 (2023) 108723, DOI 10.1016/j.dib.2022.108723; Zenodo v3 DOI 10.5281/zenodo.7828879 (CC BY 4.0). Obtain both exact named original CSV files directly from the source and place under raw/. The manifest lists original hashes and lossless part hashes. Raw channels, timestamps, derived day/window inputs and ledgers are not redistributed. Code CC0 as in R10.
- Install Python dependencies from code/requirements.txt.
- `python code/intake_reunion.py`; `python code/run_reunion.py`; `python code/verify_reunion.py`.
- `python code/build_app_r11.py` uses the R10 app available in the sibling folder and R11/Portugal public aggregate tables.
- `node code/test_web_r11.cjs public/r11.html` tests the interface logic (DOM stub).
Results are deterministic compatibility under stated scenarios, not certified fault-detection accuracy. No imposed shading is not an independently verified healthy state.
