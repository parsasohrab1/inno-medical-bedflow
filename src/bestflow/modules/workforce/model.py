"""Forecast aggregate hourly staffing requirements by role."""
from datetime import datetime, timedelta
from bestflow.core.contracts import ModuleResult, ModuleStatus
from bestflow.models import forecast_hourly_series

def forecast_workforce_demand(history, *, as_of: datetime, horizon_hours=24):
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    grouped = {}
    for row in history:
        role = row["role"]
        if not isinstance(role, str) or not role.strip():
            raise ValueError("role must be a non-empty string")
        grouped.setdefault(role.strip().casefold(), []).append(row)
    if not grouped:
        raise ValueError("history must not be empty")
    forecasts, window = {}, None
    for role, points in sorted(grouped.items()):
        points.sort(key=lambda p: p["timestamp"])
        stamps = [p["timestamp"] for p in points]
        if any(s.tzinfo is None or s.utcoffset() is None or s > as_of for s in stamps):
            raise ValueError("History timestamps must be timezone-aware and not future-dated")
        if any(b-a != timedelta(hours=1) for a,b in zip(stamps, stamps[1:])):
            raise ValueError(f"{role} history must contain consecutive hourly buckets")
        if as_of - stamps[-1] >= timedelta(hours=1):
            raise ValueError("Latest hourly observation must be less than one hour before as_of")
        bounds = (stamps[0], stamps[-1])
        if window is not None and bounds != window:
            raise ValueError("All roles must cover the same hourly window")
        window = bounds
        forecasts[role] = forecast_hourly_series([p["required_headcount"] for p in points], horizon=horizon_hours)
    timestamps = [(window[1] + timedelta(hours=i+1)).isoformat() for i in range(horizon_hours)]
    payload = {"timestamps": timestamps, "role_demand_forecasts": forecasts,
        "total_required_headcount_by_hour": [round(sum(forecasts[r]["forecast"][i] for r in forecasts), 2)
                                             for i in range(horizon_hours)]}
    limits = ("Forecasts represent aggregate required headcount, not individual employee assignments.",
        "History must represent approved operational demand, not actual staff present.",
        "Not a safe-staffing recommendation; credentials, acuity, labor rules and fatigue are not modeled.",
        "Empirical one-step error bands are not calibrated multi-step prediction intervals.",
        "Requires complete consecutive hourly history; monitor error and recalibrate with governance.")
    return ModuleResult.create(module="workforce_demand_forecast", payload=payload,
        result_type="predicted", data_as_of=window[1].isoformat(), data_quality=ModuleStatus.OK, limitations=limits)
