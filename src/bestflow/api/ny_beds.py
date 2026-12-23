"""Archived NY HERDS model comparison and historical forecasts."""
import gzip
import json
from datetime import date, timedelta
from pathlib import Path
from functools import lru_cache

from bestflow.models.ny_beds import dataset
from bestflow.models.ny_selected import forecast

ROOT = Path(__file__).resolve().parents[3] / "models/ny_herds"


@lru_cache(maxsize=1)
def resources():
    with gzip.open(ROOT / "selected.json.gz", "rt", encoding="utf-8") as file:
        models = json.load(file)
    report = json.loads((ROOT / "comparison.json").read_text(encoding="utf-8"))
    return models, report, dataset(2025)


def research_metrics():
    _, report, _ = resources()
    return report


def historical_forecast(document):
    if not isinstance(document, dict) or set(document) != {"facility", "unit", "as_of"}:
        raise ValueError("Provide facility, unit and as_of")
    facility, unit = document["facility"], document["unit"]
    if not isinstance(facility, str) or not facility.isascii() or not facility.isdecimal() or len(facility) != 6:
        raise ValueError("Expected a six-digit facility PFI")
    if unit not in ("icu", "acute"):
        raise ValueError("Expected icu or acute")
    if not isinstance(document["as_of"], str):
        raise ValueError("Expected an ISO calendar date")
    origin = date.fromisoformat(document["as_of"])
    models, report, groups = resources()
    history = groups.get((unit, facility), {})
    if origin.year != 2025 or origin not in history or history[origin][0] <= 0:
        raise ValueError("No positive-capacity 2025 observation at this facility and date")
    predicted = forecast(models[unit], history, origin)
    beds, occupied = history[origin]
    return {"source": "NY HERDS 2025 archive", "status": "historical_research",
        "as_of": origin.isoformat(), "facility": facility, "unit": unit,
        "observed_staffed": beds, "observed_occupied": occupied,
        "forecasts": [
            {"date": (origin + timedelta(days=lead)).isoformat(),
             "lead_days": lead, "predicted": value, "model": models[unit][str(lead)]["name"]}
            for lead, value in enumerate(predicted, 1)],
        "limitations": "Historical research only. Missing forecasts indicate insufficient history; no live data."}
