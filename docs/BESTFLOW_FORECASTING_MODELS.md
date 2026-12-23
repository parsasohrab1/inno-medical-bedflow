# BestFlow Forecasting Models

## Shared hourly forecasting engine
The dependency-free engine compares three transparent baselines: seasonal naive 24-hour, trailing 24-hour moving average, and seasonal naive 168-hour (same hour and weekday one week earlier; enabled only with at least 336 observations).

At least 49 consecutive hourly observations are required to support at least one out-of-sample rolling origin. Model selection uses up to 168 chronological one-step rolling origins, without random splitting or future leakage. MAE is reported by candidate and the lowest-error candidate is selected with a deterministic tie-break. Forecasts are recursive point estimates for 1-168 hours and are non-negative.

Output includes a nominal 90% empirical band. Its radius is the 90th percentile of pooled absolute one-step rolling-origin errors for the selected model; the same radius is applied at each forecast horizon. This is descriptive historical-error information, NOT a calibrated probabilistic prediction interval or a guarantee of coverage, especially for multi-step forecasts or changing demand.

## Patient Flow forecast
POST /api/v1/patient-flow/forecast

Body contains as_of, horizon_hours, and history. Each row contains timestamp (ISO-8601 with offset), event_type (admission, transfer, discharge), and non-negative count. Each event type must have a complete consecutive hourly series and all types must cover the same window. Output includes per-type forecasts, empirical bands, total event volume by hour, selected model and rolling-origin MAE.

## Workforce demand forecast
POST /api/v1/workforce/forecast

Body contains as_of, horizon_hours, and history. Each row contains timestamp, role, and non-negative required_headcount. Every role must cover the same consecutive hourly window. Output includes role-level and aggregate required-headcount forecasts and empirical bands.

## Validation and limitations
The API rejects missing/gapped hours, naive/future timestamps, invalid event types, short histories and unsupported horizons. Rolling-origin evaluation is more informative than a single holdout, but does not prove generalization. Monitor errors and drift, compare against local operational baselines and validate across seasonal cycles before operational reliance. Patient Flow forecasts operational event volumes only. Workforce forecasts aggregate demand only: they do not assign people, optimize rosters, or establish safe staffing. These are prototypes requiring local data validation, governance and human review.

## Forecast cutoffs and local research artifacts

The final hourly observation must be at or before as_of and less than one hour old.
The first prediction is one hour after that observation. data_as_of records
the actual observation time. Stale or incomplete histories and non-finite
numbers produce HTTP 400. A ward census forecast requires a completed stay.
Without a historical threshold, discharge screening returns an empty list.

Install the package or set PYTHONPATH=src before running training scripts.
BESTFLOW_ARTIFACT_ROOT overrides the default data/processed directory for
training, validation and API reads. Use only a trusted local directory.
Explicit script input/output flags take precedence. Keep the matchrn,
rki_icu and utah_adt subdirectories under this root.

Default tests use temporary synthetic fixtures for research API contracts.
For the original snapshot checks, install the workforce-ml extra, prepare
the documented MatchRN models, metrics and repeated validation report plus
the RKI model, then run:

    BESTFLOW_RUN_RESEARCH=1 PYTHONPATH=src python -m unittest discover -s tests -v
