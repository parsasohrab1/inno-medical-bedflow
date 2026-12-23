# BestFlow Emergency Management â€” v0.1

## Status
An initial, independently testable descriptive analytics module is implemented under src/bestflow/modules/emergency. This is a software prototype; no hospital data integration or operational validation has been completed.

## Scope
The module summarizes timestamped visit events: arrival volume, visits still open at an observation cutoff, time from arrival to first assessment, and completed visit length of stay.

It does **not** assign triage acuity, recommend clinical priority, diagnose, recommend treatment, predict patient outcomes, or dispatch resources.

## Input contract
Each EmergencyVisit contains a non-empty unique pseudonymous visit_id, a timezone-aware arrived_at timestamp, and optional timezone-aware assessment_started_at and departed_at timestamps. The as_of observation cutoff must also be timezone-aware. Events after the cutoff and non-chronological events are rejected. Missing events are not imputed.

## Output
The shared ModuleResult envelope identifies module, schema version, generation time, data cutoff, quality status, result type, payload, and limitations. Results are labeled observed; this module does not generate predictions or scenarios.

## Metrics
- visit_count: visits in the supplied batch.
- waiting_count_as_of: visits with no recorded departure at as_of.
- mean and median wait to assessment: only visits with assessment timestamps.
- mean completed length of stay: only visits with departure timestamps.
- arrivals_by_hour: arrival counts grouped by hour in each timestamp's own timezone.

## Validation
The module rejects duplicate/empty identifiers, naive timestamps, events after the observation cutoff, and non-chronological events. Empty input is marked partial. Unit tests use deterministic synthetic fixtures and are not evidence of hospital performance.

## Production prerequisites
Obtain authorization and a data agreement; map local ED event definitions; validate timestamp semantics, time zones, missingness and clock synchronization; establish role-based access, audit, retention and security controls; compare metrics with trusted source-system reports; and perform prospective workflow validation with ED stakeholders. Do not interpret a waiting count as a clinically prioritized queue.
