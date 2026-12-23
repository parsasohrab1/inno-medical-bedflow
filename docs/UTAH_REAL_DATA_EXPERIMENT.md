# Real-data training experiment: University of Utah room occupancy

## Dataset and provenance

- Source: [The Hive, University of Utah](https://hive.utah.edu/records/en89r-kqb67)
- DOI: [10.7278/S50d-6wz0-jk8j](https://doi.org/10.7278/S50d-6wz0-jk8j)
- Creators: Candace Haroldsen, Michael Rubin, Molly Leecaster
- Source study period: 2018; source dates are redacted and represented as StudyDay indices.
- License: CC BY-NC as stated in the source README. Attribute the creators and do not use commercially without appropriate rights.

The workbook was downloaded again from the official record on 2026-12-22. Its SHA-256 matched the preserved source file:
`BED4F0DF31FB1E3E0A0B7E9F5A5F7FE00E7D6EBA36475CCC064AD5AF644641AA`.

## Data preparation

Command:

```powershell
$env:PYTHONPATH = "src"
python -m inno_medical_bedflow prepare-utah
```

Observed preparation results:

- 1,120 source rows
- 20 distinct room aliases
- 56 observed study days (StudyDay 1–56)
- 1,231 valid occupied-room intervals exported
- 245 empty-room intervals skipped
- 1,884 blank slots skipped
- 0 invalid intervals
- No ward mapping or staffed capacity in the source

Daily targets are mean concurrent occupied rooms and peak concurrent occupied rooms. They are counts of rooms, not beds or occupancy percentages. Missing days are not imputed.

## Training and evaluation

The benchmark uses an expanding-window rolling-origin evaluation, with 28 initial training days, a 7-day forecast horizon and a 7-day step. Four chronological origins produced 28 forecasts per target and strategy. Strategies are persistence, trailing 7-day mean, lag-7 and simple exponential smoothing (SES). SES alpha is selected only from the training window by inner chronological one-step validation.

Run the reproducible final fit:

```powershell
$env:PYTHONPATH = "src"
python scripts/train_utah_occupancy.py
```

The script selects the lowest rolling-origin MAE strategy separately for each target, then fits that strategy on all 56 observed study days. The local artifact is written to `data/processed/utah_adt/trained_model.json`; source data and generated artifacts are intentionally not committed.

### Primary backtest results

| Target | Strategy | Forecasts | MAE (rooms) | RMSE (rooms) |
|---|---|---:|---:|---:|
| Mean concurrent occupied rooms | Persistence | 28 | 0.977871 | 1.193423 |
| Mean concurrent occupied rooms | Trailing mean 7 | 28 | 1.574205 | 1.817763 |
| Mean concurrent occupied rooms | Lag 7 | 28 | 1.539982 | 2.048121 |
| Mean concurrent occupied rooms | SES | 28 | **0.924650** | **1.107762** |
| Peak concurrent occupied rooms | Persistence | 28 | **1.035714** | **1.401530** |
| Peak concurrent occupied rooms | Trailing mean 7 | 28 | 1.617347 | 1.899248 |
| Peak concurrent occupied rooms | Lag 7 | 28 | 1.821429 | 2.244040 |
| Peak concurrent occupied rooms | SES | 28 | 1.140703 | 1.430588 |

The final training script uses SES for mean concurrent occupancy and persistence for peak occupancy under this primary configuration. Selection is based on the stated backtest only; the small number of origins makes the ranking uncertain.

## Important limits

This is a real-data, retrospective, single-source experiment—not production training or clinical validation. The dataset does not provide complete patient-level admissions/transfers/discharges, ward labels, staffed bed capacity, or verified calendar weekdays. Therefore this experiment does not train the dashboard's emergency, workforce, or full patient-flow modules, and cannot support occupancy percentages, safe-staffing recommendations, clinical decisions, or a TRL upgrade.

A more complete ED patient-flow dataset from UCLH is described in the [patientflow project](https://github.com/UCL-CORU/patientflow), but access to the anonymised real patient dataset is requested through Zenodo; it was not downloaded or used in this experiment.
