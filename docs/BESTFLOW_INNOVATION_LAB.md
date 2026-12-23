# BestFlow Innovation Lab v0.11
Three API-first experimental modules with synthetic sample buttons on the local dashboard under **Innovation Lab**. No live data or automated clinical operations.

### Capacity Sentinel
`POST /api/v1/innovation/capacity-sentinel`
```json
{"observations":[{"date":"2025-01-01","staffed":20,"occupied":16},{"date":"2025-01-03","staffed":20,"occupied":21}]}
```
Flags missing calendar days, occupancy exceeding capacity, zero capacity and heuristic jumps. Duplicates and ill-typed values receive HTTP 400. Flags are **data quality signals**, not alerts about patient safety.

### Surge Lab
`POST /api/v1/innovation/surge-lab`
```json
{"staffed_beds":20,"occupied_beds":16,"daily_arrivals":5,"daily_departures":4,"horizon_days":7,"scenarios":[{"name":"baseline","arrival_multiplier":1,"capacity_delta":0},{"name":"surge","arrival_multiplier":1.5,"capacity_delta":-2}]}
```
Deterministic day-wise approximation with arrivals then departures. Excess demand is shown instead of silently clipped; not suitable for operational allocation.

### Model Watch
`POST /api/v1/innovation/model-watch`
```json
{"observations":[{"date":"2025-01-01","actual":10,"predicted":10,"baseline":9},{"date":"2025-01-02","actual":11,"predicted":11,"baseline":10},{"date":"2025-01-03","actual":12,"predicted":15,"baseline":11},{"date":"2025-01-04","actual":13,"predicted":19,"baseline":12}]}
```
Returns MAE/RMSE/mean signed error versus persistence, diagnostic change across chronological halves and manual-review flags. It is not a statistical drift test. Use temporally matched predictions and actuals; no model is re-trained or promoted.

Run `python -m unittest tests.test_bestflow_innovation -v` or the whole suite. Deployed research preview may be a static snapshot: the local Python WSGI server is required for these new live API requests.
