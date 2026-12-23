# Utah occupancy forecasting sensitivity analysis

This follow-up evaluates how model rankings change when the initial training window and forecast horizon change. It uses the same 56 observed StudyDays and the same leakage-safe expanding-window method.

## Configurations

| Initial training days | Forecast horizon | Step | Rolling origins |
|---:|---:|---:|---:|
| 21 | 3 | 3 | 11 |
| 21 | 7 | 7 | 5 |
| 28 | 7 | 7 | 4 |
| 35 | 7 | 7 | 3 |
| 21 | 14 | 7 | 4 |

For every origin, all forecasts use only observations up to that origin. SES alpha is selected by one-step chronological validation inside the training window. The alpha values shown below are the distinct selected values across origins, not a single globally tuned value.

## Selected MAE results

Values are measured in occupied rooms. Each cell reports the best-performing method for that target and configuration, with its MAE.

| Training / horizon | Mean occupied rooms | Peak occupied rooms |
|---|---|---|
| 21 / 3 days | Trailing mean (7): 1.367605 | Trailing mean (7): 1.450217 |
| 21 / 7 days | SES: 1.505165 | SES: 1.181137 |
| 28 / 7 days | SES: 0.924650 | Persistence: 1.035714 |
| 35 / 7 days | SES: 0.910625 | Persistence: 1.047619 |
| 21 / 14 days | Trailing mean (7): 1.360590 | Trailing mean (7): 1.477041 |

## What changed?

- The preferred method is not invariant to the evaluation setup. SES is competitive for seven-day forecasts, especially with 28 or 35 initial training days.
- For the 14-day horizon, trailing mean (7) has lower MAE than SES for both targets in this sample.
- The selected SES alpha varies across origins: for mean occupancy, the observed choices are 0.4 and 0.9; for peak occupancy, choices span 0.2, 0.4, 0.5, 0.6, and 0.9. This indicates parameter-selection variability rather than a stable universal alpha.
- The 21-day / 3-day configuration has more origins (11) but evaluates a different horizon and forecast sample from the seven-day configurations. Scores across configurations should not be treated as a direct head-to-head ranking.

## Reproduce

```bash
PYTHONPATH=src python -m inno_medical_bedflow sensitivity-utah
```

The command writes `sensitivity_report.json` and `sensitivity_summary.csv` under `data/processed/utah_adt/`.

## Limitations

There are only 56 study-relative observations and at most 11 origins in these configurations. StudyDay is not a calendar date, and the dataset represents room occupancy rather than ward-level beds or staffed capacity. No clinical or operational validation is performed. This sensitivity analysis does not establish TRL 5 or support deployment decisions.
