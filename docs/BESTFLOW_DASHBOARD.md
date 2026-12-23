# BestFlow operations dashboard

## Local run

From the repository root:

```powershell
$env:PYTHONPATH = "src"
python -c "from wsgiref.simple_server import make_server; from bestflow.api import create_app; make_server('127.0.0.1', 8000, create_app()).serve_forever()"
```

Open http://127.0.0.1:8000/dashboard.

## Dashboard sections

- **Executive overview:** cross-module headline indicators.
- **Emergency operations:** visit volume, open visits at cutoff, assessment wait, completed stay, assessed/completed counts and arrivals by hour.
- **Patient flow:** admissions, transfers, discharges, distinct pseudonymous references, event intervals, hourly activity and type/location breakdown.
- **Workforce coverage:** overall time-weighted coverage, required/assigned staff-hours, understaffed shift/role-interval counts and role-level coverage.
- **Predictive operations:** 24-hour patient movement and aggregate workforce demand forecasts, selected baseline and rolling-origin MAE. Hover over a forecast bar to inspect its aggregate empirical error band.
- **Data quality and provenance:** endpoint, result type, quality status, data-as-of timestamp and module limitations.

## Synthetic demo workflow

Select **Load demo data**. The browser generates synthetic, timestamped records and submits them to all five same-origin endpoints:

- `POST /api/v1/emergency/summary`
- `POST /api/v1/patient-flow/summary`
- `POST /api/v1/workforce/coverage`
- `POST /api/v1/patient-flow/forecast`
- `POST /api/v1/workforce/forecast`

Forecast examples contain 336 consecutive hourly observations (14 days) per event type/role and request a 24-hour horizon. This allows the weekly seasonal baseline to be evaluated alongside the daily seasonal-naive and moving-average baselines. All sample records and resulting values are illustrative; they are not actual hospital data. **Refresh** regenerates and recalculates the demo dataset.

## Safety and interpretation

The page is a local development interface, not an authenticated hospital dashboard. Do not enter direct identifiers, clinical notes, or patient-level sensitive information. The API does not provide authentication, authorization, audit logging, or live HIS/EHR connectivity. Do not expose it on a shared network.

Patient movement counts do not represent current census, staffed beds, bed capacity or occupancy. Workforce coverage is based only on supplied aggregate shift assignments; it does not detect individual double-booking, validate competencies, fatigue, labor rules or safe staffing ratios. Forecasts are prototype estimates. Their nominal 90% empirical bands use pooled one-step rolling-origin errors and are not calibrated multi-step prediction intervals or guarantees of coverage. None of the modules provides clinical decisions, triage, patient prioritization, automated rostering or safe-staffing recommendations.


## Real-data occupancy study

The dashboard has a separate **Real-data occupancy study** section. It reports the external University of Utah ADT room-occupancy experiment, not the synthetic demo submissions. The study summary contains 56 observed StudyDays, 20 room aliases, 1,231 valid occupancy intervals and zero invalid intervals. It shows rolling-origin model comparisons and the final 7-study-day fitted baselines.

The dataset is available from [The Hive record](https://hive.utah.edu/records/en89r-kqb67), DOI [10.7278/S50d-6wz0-jk8j](https://doi.org/10.7278/S50d-6wz0-jk8j), under the CC BY-NC terms stated by the source. Full preparation, checksums, evaluation protocol, MAE/RMSE results and limitations are documented in [UTAH_REAL_DATA_EXPERIMENT.md](UTAH_REAL_DATA_EXPERIMENT.md).

This external dataset contains room occupancy intervals only. It has no ward mapping or staffed-bed capacity and does not provide complete patient-level ADT event histories. Therefore the section must not be interpreted as a live census, occupancy percentage, full patient-flow validation, or workforce forecast. The Emergency, Patient Flow and Workforce demo panels remain synthetic and are explicitly labeled as such.


## MatchRN Workforce research baseline

A separate panel in Workforce Coverage reads the locally trained MatchRN evaluation summary from GET /api/v1/workforce/research-metrics. The local optional model artifacts also support POST /api/v1/workforce/research-predict for explicitly supplied feature rows. This is separate from synthetic operational demo submissions. Training requires the optional workforce-ml dependencies and a locally downloaded CSV; no raw MatchRN data or trained model artifacts are committed. See MATCHRN_WORKFORCE_EXPERIMENT.md. The survey data are not live rosters and model outputs must not be used for staffing, clinical, or employee-performance decisions.
