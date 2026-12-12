# Repeat Encounters EDA

This project analyzes the **November 2021** Synthea 1K Sample Synthetic Patient Records CSV archive. The main analysis uses 2016-01-01 through 2020-12-31 and includes patients with at least one valid visit in that window. A sensitivity analysis repeats the same five-year analysis for patients born before the window and alive through its end. The older April 2020 input files are retained in `data/apr2020/` for provenance and are not used by the current notebook.

## Analysis workflow

1. **Load and audit the source.** Read 1,163 patient rows and 61,459 encounter rows. Check ID uniqueness, encounter-to-patient links, and missing or invalid `START` timestamps. These checks find no duplicate IDs, unmatched encounters, or invalid `START` values.
2. **Remove post-death records.** Exclude 165 encounters whose `START` date is later than the patient's recorded death date. Encounters on the death date remain eligible.
3. **Choose the main cohort.** Keep valid encounters from 2016-01-01 through 2020-12-31 and patients with at least one such encounter: 1,017 patients and 15,478 encounter rows.
4. **Define a visit.** Merge rows with the same patient and identical `START` timestamp into one visit, retaining all recorded encounter classes. Merging 224 additional same-time rows yields 15,254 distinct visits.
5. **Calculate counts and overall gaps.** The median patient has 10 visits (IQR 7–17). Sort visits by patient and `START`; calculate elapsed days between consecutive visits. The first visit has no gap. Eight single-visit patients contribute to visit counts but not gap statistics. The remaining visits yield 14,237 gaps with a median of 33 days (IQR 16–147).
6. **Calculate within-class gaps.** For each patient and encounter class, measure from one visit containing that class to the next visit containing the same class. A visit with multiple classes contributes once to each applicable class, so class visit counts can sum to more than the total distinct visits. Report patient and gap denominators with each class median and IQR.
7. **Check sensitivity to processing choices.** Keeping every encounter row creates 224 zero-day gaps and gives a 31.7-day median, versus no zero-day gaps and a 33.0-day median after merging. Restricting the same 2016–2020 analysis to 944 patients with full five-year follow-up gives a 31.4-day median gap.
8. **Present the results.** Six figures show visits per patient, gap-length bands, within-class repeat gaps, example patient timelines, the effect of merging same-time records, and the full-follow-up sensitivity result. The notebook, PDF, and slides use the same definitions and results.

These are descriptive results from simulated records; they do not estimate real-world patient behavior or clinical need.

## Run the notebook with uv

From this folder:

```sh
uv sync
uv run python -m jupyterlab
```

Open `src/Repeat_Encounters_EDA.ipynb` and run all cells. To regenerate the notebook source, figures, PDF report, and presentation from the same definitions, run `uv run python src/build_deliverables.py`, then execute the notebook with `uv run python -m nbconvert --to notebook --execute --inplace src/Repeat_Encounters_EDA.ipynb`.

## Deliverables

- `spec/` - assignment brief and deliverables image
- `data/` - source CSV files
- `src/Repeat_Encounters_EDA.ipynb` - reproducible descriptive analysis
- `report/Final_Report.pdf` - final written report
- `report/Repeat_Encounters_Presentation.pptx` - ten-slide presentation with speaker notes
- `report/figures/` - exported notebook figures

