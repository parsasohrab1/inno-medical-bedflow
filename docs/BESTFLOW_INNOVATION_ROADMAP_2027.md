# BestFlow innovation roadmap (2027)
Last updated: 2026-12-23. Research prototype, not clinical or production release.

## Baseline and evidence
Existing modules: ED descriptive analytics, patient movement events, aggregate workforce coverage, hourly demand forecasts, RKI/DIVI national ICU, Utah room occupancy, NY HERDS facility aggregate staffed/occupied ICU and acute care. NY models use 2022 temporal selection and 2025 retrospective testing; this does not prove generalization to unseen hospitals. MatchRN model artifacts may be unavailable locally. No live HIS/EHR, identity, authorization, security hardening or prospective clinical validation.

## Delivered v0.11 research APIs
| Module | Endpoint | Inputs | Outputs | Guardrails |
|---|---|---|---|---|
| Capacity Sentinel | POST /api/v1/innovation/capacity-sentinel | 1..1000 daily aggregate dates, staffed, occupied | missing dates, zero capacity, occupancy inconsistencies, heuristic jumps | No imputation, no patient records, not real-time alerts |
| Surge Lab | POST /api/v1/innovation/surge-lab | occupied/staffed, aggregate arrivals/departures, up to 10 scenarios and 30 days | per-day projected demand and capacity-excess comparison | Static arithmetic only; not optimizer or care recommendation |
| Model Watch | POST /api/v1/innovation/model-watch | 4..10000 matched actual/model/persistence predictions | MAE, RMSE, bias, temporal split diagnostic | Threshold flags only; no automated retraining |
All responses follow ModuleResult schema v1 and do not persist submitted data. Tests cover invalid shapes, NaN, duplicate dates, gaps and scenario overflow.

## Phase A — reproducible research and observability (Jan–Feb 2027)
P0: provenance manifests, dataset licenses/access checks, artifact lineage; timestamp-aware data-quality scorecards; reproducible CI fixtures. P0: validate v0.11 endpoints with real NY archive extracts and document exclusions and denominator consistency.
**Exit:** passing CI, provenance for every evaluated chart, historical evaluation report, zero patient identifiers in public research artifacts.

## Phase B — uncertainty and validation (Mar–Apr 2027)
P1: conformal or quantile prediction intervals with time-based calibration and measured empirical coverage. P1: site-stratified error across ICU/acute, weekday and capacity bands; paired baseline comparisons; bootstrap confidence intervals by facility. P1: missingness, trend drift, and incident review reports (no automatic actions).
**Exit:** interval coverage report, subgroup data card, prespecified acceptance thresholds and reproducible evaluation.

## Phase C — decision support sandbox (May–Jun 2027)
P1: discrete-event simulation for ED boarding and discharge queues once suitable event-level de-identified data exist. P1: constraint-aware, human-reviewable bed and capacity what-if planning. P2: equipment downtime and operating room scenario plug-ins if equipment/OR data permissions are obtained.
**Exit:** simulator is checked against historical traces and rules; no autonomous allocation; human override and explanation demonstrated.

## Phase D — interoperability and safety (Jul–Sep 2027)
P0: agreed HL7/FHIR mapping, site-specific identifiers, consent/authorization and DPIA/security design. Role-based auth, least privilege, encrypted transport, audit trails, tenant separation and retention limits. Read-only integration to one consenting hospital under contract.
**Exit:** security review, authorization tests, monitoring and rollback runbooks; no PHI in public repo.

## Phase E — prospective monitored pilot (Oct–Dec 2027)
Silent-mode predictions and blinded quality reports; monitor freshness, latency, alerts, drift, model availability, clinical workflow impact; compare to existing planning and collect reviewer feedback. Independent site validation is a gate, not a calendar promise.
**Exit:** agreed prospective endpoints, safety/ethics approval, documented human oversight, measured performance and decision about TRL advancement.

## Backlog
P0 data contracts and schema migration; P0 independent evaluation and leakage controls; P0 authentication before network-exposed API; P1 forecasting intervals; P1 research dashboard widgets; P1 time-series and facility-stratified monitoring; P2 optimization only after validated operational constraints; P2 read-only Persian/English provenance-aware copilot with prompt-injection isolation; P2 federated learning exploration subject to hospital agreements.

## Acceptance metrics
MAE and RMSE versus persistence, out-of-time and out-of-facility performance, interval coverage and width, feature freshness, missing daily share, invalid occupancy rate, false alarm review burden, API error rate, accessibility score, approval and rollback success. Targets must be pre-agreed with pilot sites, not invented from research backtests.
