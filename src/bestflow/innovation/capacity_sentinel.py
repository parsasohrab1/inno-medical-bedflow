"""Capacity data observability; never a clinical alerting system."""
from datetime import date
from statistics import median
from bestflow.core.contracts import ModuleResult, ModuleStatus

def _integer(value, name):
    if type(value) is not int or value < 0 or value > 1000000:
        raise ValueError(f"{name} must be a non-negative integer <= 1000000")
    return value

def analyze(document):
    if not isinstance(document, dict) or set(document) != {"observations"}:
        raise ValueError("Provide only observations")
    rows = document["observations"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("observations must contain 1..1000 rows")
    parsed = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {"date", "staffed", "occupied"}:
            raise ValueError(f"observations[{i}] must have date, staffed, occupied")
        try:
            day = date.fromisoformat(row["date"])
        except (ValueError, TypeError):
            raise ValueError(f"observations[{i}].date must be ISO YYYY-MM-DD") from None
        parsed.append((day, _integer(row["staffed"], "staffed"),
                       _integer(row["occupied"], "occupied")))
    if len({r[0] for r in parsed}) != len(parsed):
        raise ValueError("Duplicate observation dates are not supported")
    parsed.sort()
    notices = []
    baseline = [r[2] for r in parsed if 0 < r[1] and r[2] <= r[1]]
    typical = median(baseline) if baseline else 0
    for i, (day, capacity, occupied) in enumerate(parsed):
        if not capacity:
            notices.append({"date": day.isoformat(), "code": "zero_staffed", "severity": "quality",
                            "message": "No positive staffed capacity reported"})
        if occupied > capacity:
            notices.append({"date": day.isoformat(), "code": "occupied_exceeds_staffed",
                            "severity": "quality", "message": "Reported occupancy exceeds staffed capacity"})
        if i:
            prev_day, prev_capacity, prev_occupied = parsed[i-1]
            gap = (day-prev_day).days
            if gap > 1:
                notices.append({"date": day.isoformat(), "code": "missing_calendar_days",
                                "severity": "quality", "days_missing": gap-1,
                                "message": "Consecutive daily observations are missing"})
            if capacity and prev_capacity and occupied <= capacity and prev_occupied <= prev_capacity:
                threshold = max(10, typical*0.5)
                if abs(occupied-prev_occupied) > threshold:
                    notices.append({"date": day.isoformat(), "code": "occupancy_jump",
                                    "severity": "review", "delta_beds": occupied-prev_occupied,
                                    "message": "Unusually large change against a heuristic threshold"})
    return ModuleResult.create(module="capacity_sentinel", result_type="observed",
        data_as_of=parsed[-1][0].isoformat(),
        data_quality=ModuleStatus.PARTIAL if any(n["severity"]=="quality" for n in notices) else ModuleStatus.OK,
        payload={"observations": len(parsed), "notice_count": len(notices),
                 "median_valid_occupied": typical, "notices": notices},
        limitations=("Heuristic flags only; not calibrated anomaly probabilities or clinical warnings.",
                     "Missing days are flagged and never imputed; no patient-level data." )).to_dict()
