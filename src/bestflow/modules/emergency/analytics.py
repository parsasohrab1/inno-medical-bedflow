"""Descriptive emergency-flow analytics; not a clinical triage or decision tool."""
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from statistics import mean, median
from typing import Iterable
from bestflow.core.contracts import ModuleResult, ModuleStatus

@dataclass(frozen=True)
class EmergencyVisit:
    visit_id: str
    arrived_at: datetime
    assessment_started_at: datetime | None = None
    departed_at: datetime | None = None

def _minutes(start: datetime, end: datetime) -> float:
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("All timestamps must be timezone-aware")
    value = (end - start).total_seconds() / 60
    if value < 0:
        raise ValueError("Visit timestamps must be chronological")
    return value

def analyze_emergency_flow(visits: Iterable[EmergencyVisit], *, as_of: datetime) -> ModuleResult:
    """Summarize arrival volume, observed waits, completed length of stay and open queue."""
    if as_of.tzinfo is None:
        raise ValueError("as_of must be timezone-aware")
    rows = list(visits)
    ids = [v.visit_id for v in rows]
    if any(not value for value in ids) or len(ids) != len(set(ids)):
        raise ValueError("visit_id values must be non-empty and unique")
    waits: list[float] = []
    completed_los: list[float] = []
    arrivals_by_hour: Counter[str] = Counter()
    waiting_now = 0
    for visit in rows:
        if visit.arrived_at.tzinfo is None:
            raise ValueError("All timestamps must be timezone-aware")
        if visit.arrived_at > as_of:
            raise ValueError("Arrival cannot be later than as_of")
        arrivals_by_hour[visit.arrived_at.strftime("%H:00")] += 1
        if visit.assessment_started_at is not None:
            if visit.assessment_started_at > as_of:
                raise ValueError("Assessment cannot be later than as_of")
            waits.append(_minutes(visit.arrived_at, visit.assessment_started_at))
        if visit.departed_at is not None:
            if visit.departed_at > as_of:
                raise ValueError("Departure cannot be later than as_of")
            if visit.assessment_started_at is not None and visit.departed_at < visit.assessment_started_at:
                raise ValueError("Departure cannot precede assessment start")
            completed_los.append(_minutes(visit.arrived_at, visit.departed_at))
        else:
            waiting_now += 1
    payload = {"visit_count": len(rows), "waiting_count_as_of": waiting_now,
        "assessed_count": len(waits), "completed_count": len(completed_los),
        "mean_wait_to_assessment_minutes": round(mean(waits), 2) if waits else None,
        "median_wait_to_assessment_minutes": round(median(waits), 2) if waits else None,
        "mean_completed_length_of_stay_minutes": round(mean(completed_los), 2) if completed_los else None,
        "arrivals_by_hour": dict(sorted(arrivals_by_hour.items()))}
    limitations = ("Descriptive workflow analytics only; no clinical triage or patient prioritization is performed.",
        "Metrics depend on complete and consistently recorded event timestamps.",
        "Production use requires authorized hospital data, local workflow validation, privacy controls, and monitoring.")
    return ModuleResult.create(module="emergency_flow", payload=payload, data_as_of=as_of.isoformat(),
        data_quality=ModuleStatus.OK if rows else ModuleStatus.PARTIAL, limitations=limitations)
