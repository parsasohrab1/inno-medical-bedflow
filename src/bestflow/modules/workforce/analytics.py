"""Descriptive time-weighted shift coverage analytics; no automated rostering."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from bestflow.core.contracts import ModuleResult, ModuleStatus


@dataclass(frozen=True)
class ShiftAssignment:
    assignment_id: str
    role: str
    starts_at: datetime
    ends_at: datetime
    required_headcount: int = 0
    assigned_headcount: int = 0


def analyze_staffing_coverage(
    assignments: Iterable[ShiftAssignment], *, as_of: datetime
) -> ModuleResult:
    """Summarize role coverage and time-weighted gaps across shift intervals.

    Concurrent assignments for the same role are summed. Callers must therefore
    supply non-duplicated team/ward assignments; this function cannot identify
    an individual staff member assigned to overlapping shifts.
    """
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    rows = list(assignments)
    ids = [row.assignment_id for row in rows]
    if any(not isinstance(value, str) or not value.strip() for value in ids):
        raise ValueError("assignment_id values must be non-empty strings")
    if len(ids) != len(set(ids)):
        raise ValueError("assignment_id values must be unique")

    coverage = defaultdict(lambda: {
        "shifts": 0, "required": 0, "assigned": 0,
        "understaffed_shifts": 0, "required_staff_minutes": 0.0,
        "assigned_staff_minutes": 0.0,
    })
    total_required = total_assigned = understaffed = 0
    by_role = defaultdict(list)

    for index, row in enumerate(rows):
        if not isinstance(row.role, str) or not row.role.strip():
            raise ValueError(f"assignments[{index}].role must be non-empty")
        if any(stamp.tzinfo is None or stamp.utcoffset() is None
               for stamp in (row.starts_at, row.ends_at)):
            raise ValueError("Shift timestamps must be timezone-aware")
        if row.ends_at <= row.starts_at:
            raise ValueError("Shift end must be later than shift start")
        for field, value in (("required_headcount", row.required_headcount),
                             ("assigned_headcount", row.assigned_headcount)):
            if type(value) is not int or value < 0 or value > 10000:
                raise ValueError(f"{field} must be an integer between 0 and 10000")

        role = row.role.strip().casefold()
        bucket = coverage[role]
        minutes = (row.ends_at - row.starts_at).total_seconds() / 60
        bucket["shifts"] += 1
        bucket["required"] += row.required_headcount
        bucket["assigned"] += row.assigned_headcount
        bucket["understaffed_shifts"] += int(row.assigned_headcount < row.required_headcount)
        bucket["required_staff_minutes"] += row.required_headcount * minutes
        bucket["assigned_staff_minutes"] += row.assigned_headcount * minutes
        total_required += row.required_headcount
        total_assigned += row.assigned_headcount
        understaffed += int(row.assigned_headcount < row.required_headcount)
        by_role[role].append(row)

    role_results = {}
    total_required_minutes = total_assigned_minutes = 0.0
    total_understaffed_minutes = 0.0
    total_understaffed_intervals = 0

    for role, shifts in sorted(by_role.items()):
        boundaries = sorted({point for shift in shifts for point in (shift.starts_at, shift.ends_at)})
        understaffed_minutes = 0.0
        understaffed_intervals = 0
        for start, end in zip(boundaries, boundaries[1:]):
            active = [s for s in shifts if s.starts_at < end and s.ends_at > start]
            if not active:
                continue
            required = sum(s.required_headcount for s in active)
            assigned = sum(s.assigned_headcount for s in active)
            minutes = (end - start).total_seconds() / 60
            if assigned < required:
                understaffed_minutes += minutes
                understaffed_intervals += 1
        bucket = coverage[role]
        req_minutes = bucket["required_staff_minutes"]
        asg_minutes = bucket["assigned_staff_minutes"]
        role_results[role] = {
            "shifts": bucket["shifts"],
            "required_headcount_sum": bucket["required"],
            "assigned_headcount_sum": bucket["assigned"],
            "understaffed_shifts": bucket["understaffed_shifts"],
            "coverage_percent": round(100 * asg_minutes / req_minutes, 2) if req_minutes else None,
            "required_staff_hours": round(req_minutes / 60, 2),
            "assigned_staff_hours": round(asg_minutes / 60, 2),
            "understaffed_minutes": round(understaffed_minutes, 2),
            "understaffed_intervals": understaffed_intervals,
        }
        total_required_minutes += req_minutes
        total_assigned_minutes += asg_minutes
        total_understaffed_minutes += understaffed_minutes
        total_understaffed_intervals += understaffed_intervals

    payload = {
        "shift_count": len(rows),
        "role_coverage": role_results,
        "required_headcount_total": total_required,
        "assigned_headcount_total": total_assigned,
        "understaffed_shift_count": understaffed,
        "overall_coverage_percent": round(100 * total_assigned_minutes / total_required_minutes, 2) if total_required_minutes else None,
        "required_staff_hours": round(total_required_minutes / 60, 2),
        "assigned_staff_hours": round(total_assigned_minutes / 60, 2),
        "understaffed_minutes_by_role_sum": round(total_understaffed_minutes, 2),
        "understaffed_role_intervals": total_understaffed_intervals,
    }
    limits = (
        "Descriptive coverage of supplied shift aggregates; no schedule optimization or staff assignment is performed.",
        "Concurrent assignments for a role are summed; duplicate staff across overlapping assignments can overstate coverage.",
        "Does not validate credentials, competencies, labor rules, fatigue, or safe staffing ratios.",
        "Production use requires approved staffing requirements, workforce-system integration, privacy controls, and human review.",
    )
    return ModuleResult.create(
        module="workforce_coverage", payload=payload, data_as_of=as_of.isoformat(),
        data_quality=ModuleStatus.OK if rows else ModuleStatus.PARTIAL, limitations=limits,
    )
