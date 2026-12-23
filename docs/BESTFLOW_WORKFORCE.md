# BestFlow Workforce Coverage Module

## Scope
Descriptive shift-level and time-weighted coverage analytics from aggregate required/assigned headcounts. Reports role-level shift counts, headcount sums, staff-hours, weighted coverage percentage, understaffed shift count, and minutes/intervals in which the supplied aggregate coverage falls below the supplied requirement.

## Input contract
Each assignment requires a unique `assignment_id`, non-empty role, timezone-aware start/end timestamps, and non-negative integer required/assigned headcounts (maximum 10,000 each). End must be later than start. Role names are trimmed and case-folded for grouping.

## API
`POST /api/v1/workforce/coverage` with JSON body:
```json
{
  "as_of": "2026-12-22T08:00:00Z",
  "assignments": [
    {"assignment_id":"shift-001","role":"nurse","starts_at":"2026-12-22T08:00:00Z","ends_at":"2026-12-22T16:00:00Z","required_headcount":5,"assigned_headcount":4}
  ]
}
```

## Metric interpretation
Coverage percentage is weighted by required staff-minutes, not by an unweighted average of shift percentages. Understaffed minutes are calculated across time boundaries for each role. Concurrent assignments for the same role are summed. The source must avoid duplicating a team across overlapping assignments: this module has no employee identifiers and cannot detect the same person counted twice.

## Exclusions and safeguards
No employee-level data, automated scheduling, credential/competency validation, fatigue assessment, labor-law evaluation, safe-staffing recommendation, or staffing optimization. Supplied requirements are not independently validated. Human review and local governance are required.
