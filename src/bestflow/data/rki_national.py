"""Official Robert Koch-Institut national ICU snapshot (CC BY 4.0).

Only aggregate, archived daily capacities; separate adult, NICU, PICU units.
"""
import csv
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from bestflow.core.contracts import ModuleResult, ModuleStatus

SOURCE = Path(__file__).resolve().parents[3] / "data/external/rki_national/Intensivregister_Deutschland_Kapazitaeten.csv"
GROUPS = {"ERWACHSENE": "Adult ICU", "NICU": "Neonatal ICU", "PICU": "Pediatric ICU"}

def _iso(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format")
    try:
        day = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field} must be a valid ISO date") from None
    if day.isoformat() != value:
        raise ValueError(f"{field} must be in YYYY-MM-DD format")
    return day

def _count(value, field):
    if not isinstance(value, str) or not value.isdecimal():
        raise ValueError(f"Invalid nonnegative count in source: {field}")
    return int(value)

@lru_cache(maxsize=1)
def archive():
    records = {key: {} for key in GROUPS}
    with SOURCE.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        required = {"datum", "bundesland_id", "behandlungsgruppe_level_2",
                    "intensivbetten_belegt", "intensivbetten_frei", "anzahl_meldebereiche"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError("RKI source schema has changed")
        for record in rows:
            if record["bundesland_id"] != "00":
                raise ValueError("Unexpected subnational record in national snapshot")
            group = record["behandlungsgruppe_level_2"]
            if group not in GROUPS:
                raise ValueError("Unexpected treatment group in national snapshot")
            day = _iso(record["datum"], "datum")
            if day in records[group]:
                raise ValueError("Duplicate group/day record")
            used = _count(record["intensivbetten_belegt"], "intensivbetten_belegt")
            free = _count(record["intensivbetten_frei"], "intensivbetten_frei")
            reporting = _count(record["anzahl_meldebereiche"], "anzahl_meldebereiche")
            beds = used + free
            records[group][day] = {
                "date": day.isoformat(), "occupied": used, "free": free,
                "reported_capacity": beds, "reporting_areas": reporting,
                "occupancy_percent": round(100 * used / beds, 2) if beds else None,
            }
    if not all(records.values()):
        raise ValueError("RKI archive missing treatment groups")
    return records

def history(document):
    required = {"group", "start_date", "end_date"}
    if not isinstance(document, dict) or set(document) != required:
        raise ValueError("Provide group, start_date and end_date")
    group = document["group"]
    if group not in GROUPS:
        raise ValueError("group must be ERWACHSENE, NICU or PICU")
    start = _iso(document["start_date"], "start_date")
    end = _iso(document["end_date"], "end_date")
    if end < start or (end - start).days > 365:
        raise ValueError("Date range must be ordered and at most 366 calendar days")
    rows = archive()[group]
    selected = [rows[day] for day in sorted(rows) if start <= day <= end]
    if not selected:
        raise ValueError("No matching observations in the frozen archive")
    total_days = (end - start).days + 1
    count = len(selected)
    latest = selected[-1]
    return ModuleResult.create(
        module="rki_national_icu_history", result_type="observed",
        data_as_of=latest["date"],
        data_quality=ModuleStatus.PARTIAL if count != total_days else ModuleStatus.OK,
        payload={
            "source": "Robert Koch-Institut, DIVI Intensivregister, national aggregate",
            "source_version": "2026-12-22", "source_license": "CC-BY-4.0",
            "treatment_group": group, "treatment_group_label": GROUPS[group],
            "from": start.isoformat(), "through": end.isoformat(),
            "observations": count, "missing_calendar_days": total_days - count,
            "latest": latest, "daily": selected,
        },
        limitations=(
            "Frozen public snapshot; not a current/live hospital capacity feed.",
            "National reporting aggregates, not a facility-specific bed allocation tool.",
            "Reported occupied + free excludes emergency reserve and other capacity categories.",
            "Adult ICU, neonatal NICU and pediatric PICU are never combined.",
            "Changes in reporting coverage, case mix and definitions can affect comparisons.",
        )
    ).to_dict()
