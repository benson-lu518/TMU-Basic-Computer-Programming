# Repeat Encounters EDA

This project analyzes the Synthea 1K Sample Synthetic Patient Records CSV bundle. The two source files used by the notebook are in `data/`.

## Run the notebook with uv

From this folder:

```sh
uv sync
uv run jupyter lab
```

Open `src/Repeat_Encounters_EDA.ipynb` and run all cells. The executed notebook includes the analysis outputs, six labeled figures, summary tables, and interpretations.

## Deliverables

- `spec/` - assignment brief and deliverables image
- `data/` - source CSV files
- `src/Repeat_Encounters_EDA.ipynb` - reproducible descriptive analysis
- `report/Final_Report.pdf` - final written report
- `report/Repeat_Encounters_Presentation.pptx` - ten-slide presentation with speaker notes
- `report/figures/` - exported notebook figures

The analysis uses encounters dated 2010-01-01 through 2020-04-28. These records are simulated. See the notebook and report for the source citation, processing decisions, findings, and limitations.
