# BestFlow Innovation Lab v0.12 — research forecasting reliability
Added 2026-12-23. Experimental nonclinical WSGI endpoints with versioned ModuleResult responses; no persistence or patient identifiers.

## Uncertainty Lab
`POST /api/v1/innovation/uncertainty-lab` accepts:
```json
{"coverage":0.9,"calibration":[{"date":"2025-01-01","actual":10,"predicted":11}],"evaluation":[{"date":"2025-02-01","actual":10,"predicted":11}]}
```
At least **10** calibration examples are required (example above is schematic only). Calibration targets must precede all evaluation targets. The model calculates the conservative split-conformal absolute-error rank `ceil((n+1)*coverage)`, returning unbounded intervals when insufficient residuals exist for the desired rank. Lower bounds are clipped at zero for counts. Reports held-out coverage and average interval width; these have no prospective or clinical guarantee, especially if time-series exchangeability fails.

## Facility Scorecard
`POST /api/v1/innovation/facility-scorecard` accepts:
```json
{"minimum_pairs":2,"observations":[{"facility":"pseudonymous-A","date":"2025-01-01","actual":10,"predicted":11,"baseline":12},{"facility":"pseudonymous-A","date":"2025-01-02","actual":9,"predicted":10,"baseline":8}]}
```
Requires distinct facility/date pairs. Reports per-facility MAE, RMSE, signed bias, baseline MAE, qualified and omitted sites, equal-facility-weight macro MAE, observation-weighted micro MAE, and model wins. Sites below the sample threshold are excluded and explicitly reported; absence of eligible sites returns null for aggregate metrics. No statistical significance or fairness guarantee.

## Scope
Synthetic examples are wired into the local WSGI dashboard. The previously published static private dashboard is not updated merely by GitHub commit. Any real evaluation must avoid leakage across time, forecast horizons and facilities, and respect dataset usage terms. Neither API recommends clinical care, staffing or bed allocation.
