# BestFlow Patient Flow Module

## Scope
Descriptive aggregation of pseudonymous admission, transfer, and discharge events. The module reports event counts, distinct pseudonymous references, event volume by hour, event type/location counts, and the mean interval between consecutive recorded events for each pseudonymous reference.

## Input contract
Each event requires a unique `event_id`, a non-empty pseudonymous `patient_ref`, an `event_type` of `admission`, `transfer`, or `discharge`, and an ISO-8601 timestamp with an explicit UTC offset. Optional source/destination locations must be non-empty strings. The observation cutoff (`as_of`) must also be timezone-aware. Events are ordered chronologically per reference for interval calculation; the submitted batch itself need not be sorted.

## API
`POST /api/v1/patient-flow/summary` with JSON body:
```json
{
  "as_of": "2026-12-22T12:00:00Z",
  "events": [
    {"event_id":"e-001","patient_ref":"pseudo-001","event_type":"admission","occurred_at":"2026-12-22T09:00:00Z","destination_location":"Ward A"},
    {"event_id":"e-002","patient_ref":"pseudo-001","event_type":"transfer","occurred_at":"2026-12-22T10:00:00Z","source_location":"Ward A","destination_location":"Ward B"}
  ]
}
```

## Interpretation and exclusions
Inter-event time is not length of stay. Event counts do not represent current census, staffed beds, bed availability, occupancy, or discharge readiness. No patient-level recommendations or predictions are produced. Production use requires authorized source-system mapping, pseudonymization, privacy/security controls, data-quality monitoring, and local workflow validation.
