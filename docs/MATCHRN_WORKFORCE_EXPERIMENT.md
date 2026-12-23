# MatchRN Workforce Research Experiment

## Source and provenance
- Dataset: Nurse shift patterns, staffing and perceived workload.
- Zenodo record: https://doi.org/10.5281/zenodo.15248072
- Data collected in 2018 across 26 acute-care hospitals in Switzerland.
- Supplied README reports 1,962 survey rows and 62 source columns.
- The supplied README states CC BY-NC 4.0, while current Zenodo web metadata has displayed CC BY 4.0. Verify the governing license before reuse; raw data are not committed.
- Survey-based data, not a live roster or hourly operational feed.

## Models
1. C2.9: number of patients the respondent was directly responsible for during the most recent shift.
2. NASA_TLX_mean: row-wise mean of six available workload dimensions (C3.1, C3.2, C3.4, C3.5r, C3.6, C3.7).

Categorical descriptors are one-hot encoded; numeric missing values are median-imputed. Evaluation uses one 75/25 grouped split by anonymized hospital ID (HospID), holding test hospitals out. Final artifacts are refitted on all available rows and stored locally under data/processed/matchrn/ (ignored by Git).

## Reproduction
Install the optional dependency set with pip install -e ".[workforce-ml]".
Download the CSV from Zenodo, then run:
python scripts/train_matchrn_workforce.py --csv path/to/Nurse_shift_staffing_workloadMatchRN_2018.csv

The script writes two local Joblib models and metrics.json. The API exposes only evaluation summary at GET /api/v1/workforce/research-metrics; it does not accept individual-level prediction requests.

## Interpretation and limitations
These are retrospective research baselines, not staffing recommendations. The survey design does not support safe staffing thresholds, shift assignment, or clinical decisions. One internal grouped holdout is not external validation. Hospital/unit IDs are anonymized and dates shifted. Do not infer real dates or hospital identities.

## Repeated grouped validation

A second evaluation runs 10 repeated 80/20 GroupShuffleSplit holdouts, grouping by anonymized HospID. Each fold holds out complete hospitals; hospitals may recur across different folds, so fold scores are descriptive and not independent observations. Results are saved locally to data/processed/matchrn/repeated_validation.json and served as repeated_group_validation by the research metrics endpoint.

| Target | Mean MAE (SD) | Mean RMSE (SD) | Mean R² (SD) | Mean-baseline MAE |
|---|---:|---:|---:|---:|
| Patient assignment | 1.427 (0.106) | 2.145 (0.165) | 0.672 (0.053) | 2.692 |
| NASA-TLX workload | 2.061 (0.054) | 2.582 (0.069) | 0.177 (0.048) | 2.309 |

The patient-assignment model shows a consistent improvement over the mean baseline in these splits. NASA-TLX workload performance is materially weaker (low R²), so it should be treated as an exploratory association model, not a dependable individual workload estimator. This validation is still internal to one historical dataset and does not establish prospective or external validity.
