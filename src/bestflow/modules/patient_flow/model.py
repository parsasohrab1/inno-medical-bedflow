"""Forecast hourly patient movement event volumes."""
from datetime import datetime, timedelta
from bestflow.core.contracts import ModuleResult, ModuleStatus
from bestflow.models import forecast_hourly_series

def forecast_patient_flow(history, *, as_of: datetime, horizon_hours=24):
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    grouped = {}
    for row in history:
        kind = row["event_type"]
        if kind not in {"admission", "transfer", "discharge"}:
            raise ValueError("Unsupported patient-flow event_type")
        grouped.setdefault(kind, []).append(row)
    if not grouped:
        raise ValueError("history must not be empty")
    forecasts, window = {}, None
    for kind, points in sorted(grouped.items()):
        points.sort(key=lambda p: p["timestamp"])
        stamps = [p["timestamp"] for p in points]
        if any(s.tzinfo is None or s.utcoffset() is None or s > as_of for s in stamps):
            raise ValueError("History timestamps must be timezone-aware and not future-dated")
        if any(b-a != timedelta(hours=1) for a,b in zip(stamps, stamps[1:])):
            raise ValueError(f"{kind} history must contain consecutive hourly buckets")
        if as_of - stamps[-1] >= timedelta(hours=1):
            raise ValueError("Latest hourly observation must be less than one hour before as_of")
        bounds = (stamps[0], stamps[-1])
        if window is not None and bounds != window:
            raise ValueError("All event types must cover the same hourly window")
        window = bounds
        forecasts[kind] = forecast_hourly_series([p["count"] for p in points], horizon=horizon_hours)
    timestamps = [(window[1] + timedelta(hours=i+1)).isoformat() for i in range(horizon_hours)]
    payload = {"timestamps": timestamps, "event_forecasts": forecasts,
        "total_forecast_by_hour": [round(sum(forecasts[k]["forecast"][i] for k in forecasts), 3)
                                   for i in range(horizon_hours)]}
    limits = ("Operational event-volume forecast only; no clinical prediction or patient-level recommendation.",
        "Requires complete consecutive hourly counts for each event type.",
        "Empirical one-step error bands are not calibrated multi-step prediction intervals.",
        "Selection compares simple baselines using rolling-origin validation; monitor drift.")
    return ModuleResult.create(module="patient_flow_forecast", payload=payload,
        result_type="predicted", data_as_of=window[1].isoformat(), data_quality=ModuleStatus.OK, limitations=limits)
