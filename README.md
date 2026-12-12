# Repeat Encounters EDA

This project analyzes the **November 2021** Synthea 1K Sample Synthetic Patient Records CSV archive. The main analysis uses 2016-01-01 through 2020-12-31; a 2011-11-20 through 2021-11-19 analysis checks sensitivity to the observation window. The older April 2020 input files are retained in `data/apr2020/` for provenance and are not used by the current notebook.

## Run the notebook with uv

From this folder:

```sh
uv sync
uv run jupyter lab
```

Open `src/Repeat_Encounters_EDA.ipynb` and run all cells. To regenerate the notebook source, figures, PDF report, and presentation from the same definitions, run `uv run python src/build_deliverables.py`, then execute the notebook with `uv run jupyter nbconvert --to notebook --execute --inplace src/Repeat_Encounters_EDA.ipynb`.

## Deliverables

- `spec/` - assignment brief and deliverables image
- `data/` - source CSV files
- `src/Repeat_Encounters_EDA.ipynb` - reproducible descriptive analysis
- `report/Final_Report.pdf` - final written report
- `report/Repeat_Encounters_Presentation.pptx` - ten-slide presentation with speaker notes
- `report/figures/` - exported notebook figures

The main cohort includes patients with at least one valid encounter in the window. Records dated after a patient's death are excluded. Same-time records are merged into one visit while retaining all encounter classes. Overall gaps are between consecutive distinct visits; class gaps are between consecutive visits containing the same class. Single-visit patients contribute to count summaries but not gap summaries. These records are simulated.
