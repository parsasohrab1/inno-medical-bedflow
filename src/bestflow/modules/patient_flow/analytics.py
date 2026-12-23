"""Descriptive admission, transfer and discharge flow analytics."""
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from statistics import mean
from typing import Iterable

from bestflow.core.contracts import ModuleResult, ModuleStatus


@dataclass(frozen=True)
class MovementEvent:
    event_id: str
    patient_ref: str
    event_type: str
    occurred_at: datetime
    source_location: str | None = None
    destination_location: str | None = None


def analyze_patient_flow(events: Iterable[MovementEvent], *, as_of: datetime) -> ModuleResult:
    """Summarize movement events without inferring census or bed capacity."""
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    rows = list(events)
    ids = [row.event_id for row in rows]
    if any(not isinstance(value, str) or not value.strip() for value in ids):
        raise ValueError("event_id values must be non-empty strings")
    if len(ids) != len(set(ids)):
        raise ValueError("event_id values must be unique")

    allowed = {"admission", "transfer", "discharge"}
    counts, by_hour, by_type_location = Counter(), Counter(), Counter()
    timeline = {}
    for index, row in enumerate(rows):
        if not isinstance(row.patient_ref, str) or not row.patient_ref.strip():
            raise ValueError(f"events[{index}].patient_ref must be non-empty")
        if row.event_type not in allowed:
            raise ValueError(f"events[{index}].event_type must be admission, transfer, or discharge")
        if row.occurred_at.tzinfo is None or row.occurred_at.utcoffset() is None:
            raise ValueError("All event timestamps must be timezone-aware")
        if row.occurred_at > as_of:
            raise ValueError("Event cannot be later than as_of")
        for field in ("source_location", "destination_location"):
            value = getattr(row, field)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{field} must be a non-empty string when supplied")
        timeline.setdefault(row.patient_ref, []).append(row)
        counts[row.event_type] += 1
        by_hour[row.occurred_at.strftime("%H:00")] += 1
        location = row.destination_location or row.source_location
        if location:
            by_type_location[(row.event_type, location)] += 1

    gaps = []
    for patient_events in timeline.values():
        ordered = sorted(patient_events, key=lambda event: event.occurred_at)
        gaps.extend(
            (later.occurred_at - earlier.occurred_at).total_seconds() / 60
            for earlier, later in zip(ordered, ordered[1:])
        )

    payload = {
        "event_count": len(rows),
        "admission_count": counts["admission"],
        "transfer_count": counts["transfer"],
        "discharge_count": counts["discharge"],
        "distinct_patient_refs": len(timeline),
        "mean_minutes_between_events_per_patient": round(mean(gaps), 2) if gaps else None,
        "events_by_hour": dict(sorted(by_hour.items())),
        "events_by_type_and_location": {
            f"{event_type}:{location}": count
            for (event_type, location), count in sorted(by_type_location.items())
        },
    }
    limits = (
        "Descriptive movement-event analytics only; no patient-level recommendations are produced.",
        "Event counts do not represent current census, staffed beds, available capacity, or occupancy.",
        "Inter-event time is descriptive and is not a length-of-stay measure.",
        "Patient references must be pseudonymous; production use requires authorized data, local mapping validation, privacy controls and monitoring.",
    )
    return ModuleResult.create(
        module="patient_flow", payload=payload, data_as_of=as_of.isoformat(),
        data_quality=ModuleStatus.OK if rows else ModuleStatus.PARTIAL, limitations=limits,
    )
