"""JSON adapters for BestFlow forecasting endpoints."""
from datetime import datetime
from bestflow.modules.patient_flow.model import forecast_patient_flow
from bestflow.modules.workforce.model import forecast_workforce_demand

def _time(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be ISO-8601 text")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a UTC offset")
    return parsed

def patient_forecast(document):
    if not isinstance(document, dict) or set(document) != {"as_of", "horizon_hours", "history"} or not isinstance(document["history"], list):
        raise ValueError("Request must contain as_of, horizon_hours and history array")
    history = []
    for row in document["history"]:
        if not isinstance(row, dict) or set(row) != {"timestamp", "event_type", "count"}:
            raise ValueError("Each history row requires timestamp, event_type and count")
        history.append({"timestamp": _time(row["timestamp"]), "event_type": row["event_type"], "count": row["count"]})
    return forecast_patient_flow(history, as_of=_time(document["as_of"]), horizon_hours=document["horizon_hours"]).to_dict()

def workforce_forecast(document):
    if not isinstance(document, dict) or set(document) != {"as_of", "horizon_hours", "history"} or not isinstance(document["history"], list):
        raise ValueError("Request must contain as_of, horizon_hours and history array")
    history = []
    for row in document["history"]:
        if not isinstance(row, dict) or set(row) != {"timestamp", "role", "required_headcount"}:
            raise ValueError("Each history row requires timestamp, role and required_headcount")
        if type(row["required_headcount"]) not in (int, float) or row["required_headcount"] < 0:
            raise ValueError("required_headcount must be a non-negative number")
        history.append({"timestamp": _time(row["timestamp"]), "role": row["role"], "required_headcount": row["required_headcount"]})
    return forecast_workforce_demand(history, as_of=_time(document["as_of"]), horizon_hours=document["horizon_hours"]).to_dict()
