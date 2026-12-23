# Utah room-occupancy forecasting benchmark

This experiment compares three simple baselines and simple exponential smoothing (SES) on the observed daily Utah room-occupancy metrics:

- **Persistence:** repeat the latest observed value.
- **Trailing mean (7):** repeat the mean of the latest seven observed days.
- **Lag 7:** repeat the previous seven observations as the next seven values.
- **Simple exponential smoothing (SES):** smooth the training history and repeat its final level across the forecast horizon. The smoothing factor alpha is selected from 0.1 to 0.9 using one-step chronological validation within the training window only.

## Evaluation protocol

An expanding-window rolling-origin backtest starts with 28 observed study days. At each origin it forecasts the next seven observed days, then advances the origin by seven days. This yields four origins and 28 forecasts per target. Every prediction uses only rows at or before its origin. SES alpha selection also uses only the corresponding training window. Missing StudyDay values cause an error; they are never filled or treated as zero.

The lag-7 baseline is only a study-day lag benchmark. StudyDay is not a calendar date, so it must not be described as a verified weekday/weekly seasonal pattern. SES has no trend or seasonal component.

## Targets and observed results

Metrics are in units of rooms. Lower MAE/RMSE is better.

| Target | Method | Forecasts | MAE | RMSE |
|---|---|---:|---:|---:|
| Mean concurrent occupied rooms | Persistence | 28 | 0.977871 | 1.193423 |
| Mean concurrent occupied rooms | Trailing mean (7) | 28 | 1.574205 | 1.817763 |
| Mean concurrent occupied rooms | Lag 7 | 28 | 1.539982 | 2.048121 |
| Mean concurrent occupied rooms | **Simple exponential smoothing** | 28 | **0.924650** | **1.107762** |
| Peak concurrent occupied rooms | Persistence | 28 | **1.035714** | **1.401530** |
| Peak concurrent occupied rooms | Trailing mean (7) | 28 | 1.617347 | 1.899248 |
| Peak concurrent occupied rooms | Lag 7 | 28 | 1.821429 | 2.244040 |
| Peak concurrent occupied rooms | Simple exponential smoothing | 28 | 1.140703 | 1.430588 |

SES modestly improves both MAE and RMSE for the mean-occupancy target. For peak occupancy, persistence remains better on both metrics. This is a small retrospective benchmark with only four forecast origins; the results are preliminary and do not establish generalization or operational benefit.

## Run

```bash
PYTHONPATH=src python -m inno_medical_bedflow backtest-utah
```

Outputs are written to `data/processed/utah_adt/baseline_backtest.json` and `baseline_backtest_summary.csv`.

No bed capacity, ward mapping, utilization percentage, or clinical readiness is inferred. The source contains room occupancy only. This experiment is not clinical or operational validation and does not establish TRL 5.
