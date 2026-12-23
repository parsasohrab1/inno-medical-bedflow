"""Small WSGI API for BestFlow's versioned module contracts."""
import json
from math import isfinite
from pathlib import Path
from datetime import datetime
from typing import Any, Callable

from bestflow.modules.emergency.analytics import EmergencyVisit, analyze_emergency_flow
from bestflow.modules.patient_flow import MovementEvent, analyze_patient_flow
from bestflow.modules.workforce import ShiftAssignment, analyze_staffing_coverage
from bestflow.api.forecasts import patient_forecast, workforce_forecast
from bestflow.api.workforce_research import workforce_research_metrics, predict_workforce_research
from bestflow.api.icu_capacity import icu_capacity_metrics
from bestflow.api.ny_beds import historical_forecast, research_metrics as ny_metrics
from bestflow.innovation.capacity_sentinel import analyze as capacity_sentinel
from bestflow.innovation.surge_lab import run as surge_lab
from bestflow.innovation.model_watch import monitor as model_watch
from bestflow.innovation.uncertainty_lab import evaluate as uncertainty_lab
from bestflow.innovation.facility_scorecard import report as facility_scorecard
from bestflow.api.ny_reliability import evaluate as ny_reliability
from bestflow.data.rki_national import history as rki_national_history

_MAX_BODY_BYTES = 1_000_000


def _finite_number(token):
    number = float(token)
    if not isfinite(number):
        raise ValueError("JSON numbers must be finite")
    return number


def _json_response(start_response: Callable[..., Any], status: str, payload: dict[str, Any]):
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    start_response(status, [("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
        ("X-Content-Type-Options", "nosniff")])
    return [body]


def _parse_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a UTC offset")
    return parsed


def _emergency_summary(document: Any) -> dict[str, Any]:
    if not isinstance(document, dict) or set(document) != {"as_of", "visits"}:
        raise ValueError("Request must contain only as_of and visits")
    if not isinstance(document["visits"], list):
        raise ValueError("visits must be a JSON array")
    visits = []
    allowed = {"visit_id", "arrived_at", "assessment_started_at", "departed_at"}
    for index, row in enumerate(document["visits"]):
        if not isinstance(row, dict) or not set(row).issubset(allowed):
            raise ValueError(f"visits[{index}] has an invalid shape")
        if "visit_id" not in row or "arrived_at" not in row:
            raise ValueError(f"visits[{index}] requires visit_id and arrived_at")
        if not isinstance(row["visit_id"], str) or not row["visit_id"].strip() or len(row["visit_id"]) > 128:
            raise ValueError(f"visits[{index}].visit_id must be a non-empty string of at most 128 characters")
        visits.append(EmergencyVisit(row["visit_id"], _parse_timestamp(row["arrived_at"], "arrived_at"),
            _parse_timestamp(row["assessment_started_at"], "assessment_started_at") if row.get("assessment_started_at") is not None else None,
            _parse_timestamp(row["departed_at"], "departed_at") if row.get("departed_at") is not None else None))
    return analyze_emergency_flow(visits, as_of=_parse_timestamp(document["as_of"], "as_of")).to_dict()


def _patient_flow(document: Any) -> dict[str, Any]:
    if not isinstance(document, dict) or set(document) != {"as_of", "events"} or not isinstance(document["events"], list):
        raise ValueError("Request must contain as_of and events array")
    events = []
    allowed = {"event_id", "patient_ref", "event_type", "occurred_at", "source_location", "destination_location"}
    for index, row in enumerate(document["events"]):
        if not isinstance(row, dict) or not set(row).issubset(allowed):
            raise ValueError(f"events[{index}] has an invalid shape")
        required = {"event_id", "patient_ref", "event_type", "occurred_at"}
        if not required.issubset(row):
            raise ValueError(f"events[{index}] is missing required fields")
        if any(not isinstance(row[k], str) or not row[k].strip() for k in required):
            raise ValueError(f"events[{index}] required fields must be non-empty strings")
        events.append(MovementEvent(row["event_id"], row["patient_ref"], row["event_type"],
            _parse_timestamp(row["occurred_at"], f"events[{index}].occurred_at"),
            row.get("source_location"), row.get("destination_location")))
    return analyze_patient_flow(events, as_of=_parse_timestamp(document["as_of"], "as_of")).to_dict()


def _workforce_coverage(document: Any) -> dict[str, Any]:
    if not isinstance(document, dict) or set(document) != {"as_of", "assignments"} or not isinstance(document["assignments"], list):
        raise ValueError("Request must contain as_of and assignments array")
    assignments = []
    allowed = {"assignment_id", "role", "starts_at", "ends_at", "required_headcount", "assigned_headcount"}
    for index, row in enumerate(document["assignments"]):
        if not isinstance(row, dict) or not set(row).issubset(allowed):
            raise ValueError(f"assignments[{index}] has an invalid shape")
        required = {"assignment_id", "role", "starts_at", "ends_at", "required_headcount", "assigned_headcount"}
        if not required.issubset(row):
            raise ValueError(f"assignments[{index}] is missing required fields")
        if not isinstance(row["assignment_id"], str) or not row["assignment_id"].strip() or not isinstance(row["role"], str) or not row["role"].strip():
            raise ValueError(f"assignments[{index}] assignment_id and role must be non-empty strings")
        for key in ("required_headcount", "assigned_headcount"):
            if type(row[key]) is not int:
                raise ValueError(f"assignments[{index}].{key} must be an integer")
        assignments.append(ShiftAssignment(row["assignment_id"], row["role"],
            _parse_timestamp(row["starts_at"], "starts_at"), _parse_timestamp(row["ends_at"], "ends_at"),
            row["required_headcount"], row["assigned_headcount"]))
    return analyze_staffing_coverage(assignments, as_of=_parse_timestamp(document["as_of"], "as_of")).to_dict()


def create_app():
    """Return a WSGI callable; intended for local prototype use only."""
    def app(environ, start_response):
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = environ.get("PATH_INFO", "/")
        if path in {"/", "/dashboard"}:
            if method != "GET":
                return _json_response(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
            dashboard = Path(__file__).resolve().parents[3] / "frontend" / "index.html"
            try:
                body = dashboard.read_bytes()
            except OSError:
                return _json_response(start_response, "404 Not Found", {"error": "dashboard_not_found"})
            start_response("200 OK", [("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(body))),
                ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff")])
            return [body]
        if path == "/api/v1/workforce/research-predict":
            if method != "POST":
                return _json_response(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
            if environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower() != "application/json":
                return _json_response(start_response, "415 Unsupported Media Type", {"error": "content_type_must_be_application_json"})
            try:
                length = int(environ.get("CONTENT_LENGTH", "") or 0)
                if length <= 0:
                    raise ValueError("A non-empty JSON request body is required")
                if length > _MAX_BODY_BYTES:
                    return _json_response(start_response, "413 Content Too Large", {"error": "request_too_large"})
                document = json.loads(environ["wsgi.input"].read(length).decode("utf-8"),
                                  parse_constant=_finite_number, parse_float=_finite_number)
                prediction = predict_workforce_research(document)
            except RuntimeError as exc:
                return _json_response(start_response, "503 Service Unavailable", {"error": "model_unavailable", "message": str(exc)})
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                return _json_response(start_response, "400 Bad Request", {"error": "invalid_request", "message": str(exc)})
            return _json_response(start_response, "200 OK", prediction)
        if path == "/api/v1/workforce/research-metrics":
            if method != "GET":
                return _json_response(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
            metrics = workforce_research_metrics()
            if metrics is None:
                return _json_response(start_response, "503 Service Unavailable", {"error": "research_metrics_not_trained"})
            return _json_response(start_response, "200 OK", metrics)
        if path == "/api/v1/icu-capacity/research-metrics":
            if method != "GET":
                return _json_response(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
            metrics = icu_capacity_metrics()
            if metrics is None:
                return _json_response(start_response, "503 Service Unavailable", {"error": "icu_capacity_model_not_trained"})
            return _json_response(start_response, "200 OK", metrics)
        if path == "/api/v1/ny-beds/research-metrics":
            if method != "GET":
                return _json_response(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
            try:
                return _json_response(start_response, "200 OK", ny_metrics())
            except OSError:
                return _json_response(start_response, "503 Service Unavailable", {"error": "ny_model_unavailable"})
        if path == "/health":
            if method != "GET":
                return _json_response(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
            return _json_response(start_response, "200 OK", {"status": "ok", "service": "bestflow-api"})
        if path == "/api/v1/modules":
            if method != "GET":
                return _json_response(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
            return _json_response(start_response, "200 OK", {"modules": ["emergency_flow", "patient_flow", "workforce_coverage", "patient_flow_forecast", "workforce_demand_forecast", "icu_capacity_intelligence", "capacity_sentinel", "surge_lab", "model_watch", "uncertainty_lab", "facility_scorecard", "rki_national_icu_history"]})
        handlers = {"/api/v1/emergency/summary": ("POST", _emergency_summary),
            "/api/v1/patient-flow/summary": ("POST", _patient_flow),
            "/api/v1/workforce/coverage": ("POST", _workforce_coverage),
            "/api/v1/patient-flow/forecast": ("POST", patient_forecast),
            "/api/v1/workforce/forecast": ("POST", workforce_forecast),
            "/api/v1/ny-beds/historical-forecast": ("POST", historical_forecast),
            "/api/v1/innovation/capacity-sentinel": ("POST", capacity_sentinel),
            "/api/v1/innovation/surge-lab": ("POST", surge_lab),
            "/api/v1/innovation/model-watch": ("POST", model_watch),
            "/api/v1/innovation/uncertainty-lab": ("POST", uncertainty_lab),
            "/api/v1/innovation/facility-scorecard": ("POST", facility_scorecard),
            "/api/v1/ny-beds/reliability": ("POST", ny_reliability),
            "/api/v1/rki-national/history": ("POST", rki_national_history)}
        if path not in handlers:
            return _json_response(start_response, "404 Not Found", {"error": "not_found"})
        expected_method, handler = handlers[path]
        if method != expected_method:
            return _json_response(start_response, "405 Method Not Allowed", {"error": "method_not_allowed"})
        if environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower() != "application/json":
            return _json_response(start_response, "415 Unsupported Media Type", {"error": "content_type_must_be_application_json"})
        try:
            length_text = environ.get("CONTENT_LENGTH", "")
            length = int(length_text) if length_text else 0
            if length <= 0:
                raise ValueError("A non-empty JSON request body is required")
            if length > _MAX_BODY_BYTES:
                return _json_response(start_response, "413 Content Too Large", {"error": "request_too_large"})
            document = json.loads(environ["wsgi.input"].read(length).decode("utf-8"),
                                  parse_constant=_finite_number, parse_float=_finite_number)
            result = handler(document)
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return _json_response(start_response, "400 Bad Request", {"error": "invalid_request", "message": str(exc)})
        except Exception:
            return _json_response(start_response, "500 Internal Server Error", {"error": "internal_error"})
        return _json_response(start_response, "200 OK", result)
    return app
