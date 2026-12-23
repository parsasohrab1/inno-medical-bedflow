# NY HERDS model comparison

Four model families were fitted separately for ICU and acute care for each of the seven calendar-day horizons (56 candidate fits). The same lagged features, observations and fixed hyperparameters were used. Candidate training targets end before 2022-06-01; validation origins start on that date. Select by validation MAE only and refit the winner on all matched 2022 pairs. Evaluate winners on 2025 pairs. The 2025 dataset was also used in the previous ridge study, so it is a reused temporal holdout rather than a new independent test. No hyperparameter search on 2025 was performed.

Mean validation MAE across the seven leads (beds; unweighted mean of lead-specific scores):

| Model | ICU | Acute |
|---|---:|---:|
| Ridge | 1.936 | 6.650 |
| Random Forest | 1.994 | 6.892 |
| XGBoost | 1.983 | 6.875 |
| LightGBM | 1.971 | 6.885 |

Ridge was selected for all 14 unit/lead pairs. Day-7 2025 MAE: ICU 2.016 vs persistence 2.356; acute 7.230 vs persistence 8.216. [Per-lead results](../models/ny_herds/comparison.json) include train/validation sizes and test counts. [Portable selected models](../models/ny_herds/selected.json.gz) store coefficients or supported numerical trees, with no executable pickle. This run verified portable predictions against native selected estimators. Only the ridge export path was exercised by selected models; tree export paths would require equivalence verification if selected in a later run.

Run in Python 3.12:

```bash
python -m pip install -e .
python -m pip install -r requirements-ny-comparison.txt
python scripts/compare_ny_beds.py
```

The local dashboard includes historical forecasts for an existing facility PFI on an observed 2025 date and a table of evaluation results. API: GET /api/v1/ny-beds/research-metrics; POST /api/v1/ny-beds/historical-forecast with {"facility":"000583","unit":"icu","as_of":"2025-10-06"}. The historical origin must have positive staffed capacity. Missing predictions indicate insufficient history. The deployed inference uses only standard Python plus existing NumPy/data modules. No actual future capacity is used. Archive-only counts, no clinical validation, no live data. The NY hospital aggregates do not establish ward-level TRL 5 or performance in new hospitals.
