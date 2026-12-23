# Utah occupancy forecasting: horizon-wise error analysis

This analysis breaks forecast error down by lead time instead of pooling all days in a forecast window. It reuses the same expanding-window rolling-origin forecasts and the five configurations in [UTAH_SENSITIVITY.md](UTAH_SENSITIVITY.md).

## Definitions

- Horizon 1 is the next observed StudyDay after a forecast origin; horizon 7 is seven StudyDays ahead. These are not calendar dates.
- MAE is the mean absolute error across origins at that lead.
- RMSE is the square root of mean squared error across origins at that lead.
- Bias is mean(predicted - actual). Positive values indicate over-forecasting; negative values indicate under-forecasting.
- Each horizon/configuration/target/strategy row reports the number of forecasts contributing to the metric (n_forecasts).

All predictions at an origin use only observations available through that origin. SES alpha is selected within the training window by chronological one-step validation. No future test observations are used for tuning.

## Best MAE by lead: 28 training StudyDays / 7-day horizon

The following table selects the lowest-MAE method separately for each lead and target. Values are occupied rooms. This is a descriptive selection on a small retrospective sample, not a deployment recommendation.

| Lead (StudyDay) | Mean occupied rooms: best method (MAE) | Peak occupied rooms: best method (MAE) |
|---:|---|---|
| 1 | SES (1.253209) | Persistence (1.250000) |
| 2 | SES (1.055259) | Persistence (1.250000) |
| 3 | Persistence (0.863325) | SES (0.803984) |
| 4 | SES (1.415000) | SES (1.553984) |
| 5 | SES (0.342075) | Persistence (0.500000) |
| 6 | Persistence (0.504725) | Persistence (0.250000) |
| 7 | Lag-7 (0.893775) | Lag-7 (1.250000) |

The winning method changes with lead time. There is no single strategy that dominates every lead for both occupancy targets. These per-lead winners are selected on the same limited backtest sample and should not be interpreted as a separately validated model-selection procedure.

## Bias interpretation

The generated CSV includes signed bias alongside MAE and RMSE. Review bias with the error magnitudes: a positive bias signals systematic over-prediction at that lead; a negative bias signals systematic under-prediction. Bias can be close to zero even when absolute errors are large, because positive and negative errors cancel.

## Reproduce

```bash
PYTHONPATH=src python -m inno_medical_bedflow sensitivity-utah
```

The command writes:
- sensitivity_report.json: aggregate configuration metrics and all lead-time rows.
- sensitivity_summary.csv: aggregate metrics by configuration, target and strategy.
- sensitivity_horizon_summary.csv: MAE, RMSE, bias and forecast count by configuration, target, strategy and lead.

## Limitations

There are 56 study-relative observations and at most 11 rolling origins, so per-lead estimates are based on small samples. Different configurations use different origins and horizon lengths; their scores are not directly interchangeable. The source measures occupied rooms, not staffed beds, ward capacity or patient-level admission/discharge flow. No clinical or operational validation is performed. This analysis does not establish TRL 5 and does not support live hospital deployment.
