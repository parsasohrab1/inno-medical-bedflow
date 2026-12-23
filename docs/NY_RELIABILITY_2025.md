# NY HERDS reliability evaluation — Innovation Lab v0.13
Date: 2026-12-23. **Historical research only.** Endpoint: `POST /api/v1/ny-beds/reliability`

```json
{"unit":"icu","lead_days":7,"coverage":0.9,"minimum_pairs":5}
```

Uses versioned, frozen selected models from `models/ny_herds/selected.json.gz`, the archived `beds_2025.csv.gz` facility-day records and the existing feature calculator. No refit or selection against the new evaluation slice.

For each eligible facility-origin: need positive staffed capacity at origin and target, a target exactly `lead_days` ahead and minimum feature history. Exclude rather than impute incomplete records. Prediction uses information on or before **origin**, not target.

Sort all eligible **target calendar dates**, use the first 60% of unique days for pooled absolute-error conformal calibration, and the remaining strictly later dates for coverage and model error evaluation. The quantile uses `ceil((n+1)*coverage)` with unbounded fallback. Observations from the same facility and nearby days are autocorrelated; the usual split-conformal exchangeability assumption is not established. Treat empirical coverage as an estimate, **not a distribution-free guarantee**.

Aggregate and facility-stratified MAE, RMSE, signed bias and persistence MAE are computed over the later evaluation period. The facility scorecard includes sites with at least `minimum_pairs`; excluded sites and pairs are reported. Macro is equal-site average; micro is weighted by scored pairs. Details are public institution PFI identifiers only, never individual identifiers.

**Important:** NY HERDS 2025 was previously examined for model performance. This 2025 subdivision is a secondary post hoc analysis—not a genuinely untouched 2025 test and not prospective, geographically independent or clinical validation. No current occupancy can be inferred.

The dashboard has a `Historical model reliability` panel requiring the **local** Python WSGI server; the prior private published static dashboard is not automatically updated. API uses read-only archival files and computes results on request; deployment must enforce authentication and resource limits before networking to external clients. Current interface is development-only.
