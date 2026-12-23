"""Conservative ingestion for the University of Utah wide-format room-occupancy workbook.

This adapter extracts within-study-day room intervals only. It does not infer
ward membership, staffed capacity, calendar dates, or clinical readiness.
"""
import csv
import json
import os
import re
from datetime import date, datetime, time
from openpyxl import load_workbook

BASE_COLUMNS = {"room": "RoomAlias", "day": "StudyDay"}
SLOT_COLUMNS = {
    i: (f"start_dt_{i}", f"end_dt_{i}", f"PatID_{i}")
    for i in (1, 2, 3)
}


def _is_null(value):
    """Recognize blank cells and the source workbook's literal NULL marker."""
    return value is None or (isinstance(value, str) and value.strip().upper() in {"", "NULL"})


def _minutes(value):
    """Convert an Excel time/datetime or HH:MM[:SS] string to minutes since midnight."""
    if _is_null(value):
        return None
    if isinstance(value, datetime):
        value = value.time()
    if isinstance(value, time):
        return value.hour * 60 + value.minute + value.second / 60
    if isinstance(value, (int, float)):
        # Excel stores time-of-day as a fraction of a day.
        if 0 <= value < 1:
            return float(value) * 1440
        raise ValueError(f"numeric time outside Excel day fraction: {value!r}")
    if isinstance(value, str):
        match = re.fullmatch(r"\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*", value)
        if match:
            h, m, s = (int(x or 0) for x in match.groups())
            if h <= 23 and m <= 59 and s <= 59:
                return h * 60 + m + s / 60
    raise ValueError(f"unsupported time value: {value!r}")


def _is_empty_room(patient_alias):
    """Source README: PAT-9xx aliases represent empty-room/non-occupancy records."""
    if patient_alias is None:
        return False
    return bool(re.search(r"PAT-9\d\d", str(patient_alias), re.IGNORECASE))


def read_intervals(workbook_path):
    """Return (interval rows, quality report) from the first worksheet."""
    wb = load_workbook(workbook_path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    iterator = ws.iter_rows(values_only=True)
    try:
        headers = [str(v).strip() if v is not None else "" for v in next(iterator)]
    except StopIteration:
        raise ValueError("Workbook is empty")
    positions = {name: i for i, name in enumerate(headers) if name}
    required = list(BASE_COLUMNS.values()) + [
        name for triple in SLOT_COLUMNS.values() for name in triple
    ]
    missing = [name for name in required if name not in positions]
    if missing:
        raise ValueError("Unexpected workbook schema; missing columns: " + ", ".join(missing))

    intervals = []
    report = {
        "source_sheet": ws.title,
        "headers": headers,
        "rows_seen": 0,
        "intervals_exported": 0,
        "empty_room_intervals_skipped": 0,
        "blank_slots_skipped": 0,
        "invalid_intervals": [],
        "distinct_rooms": 0,
        "study_days": [],
        "capacity_inferred": False,
        "ward_mapping_available": False,
    }
    rooms, days = set(), set()
    for row_number, values in enumerate(iterator, start=2):
        if not any(v is not None for v in values):
            continue
        report["rows_seen"] += 1
        room = values[positions["RoomAlias"]]
        day_value = values[positions["StudyDay"]]
        if room is None or day_value is None:
            report["invalid_intervals"].append({"row": row_number, "reason": "missing room or study day"})
            continue
        try:
            day = int(day_value)
            if day != day_value or day < 1:
                raise ValueError
        except (TypeError, ValueError):
            report["invalid_intervals"].append({"row": row_number, "reason": "invalid StudyDay"})
            continue
        rooms.add(str(room))
        days.add(day)
        for slot, (start_name, end_name, patient_name) in SLOT_COLUMNS.items():
            start_raw = values[positions[start_name]]
            end_raw = values[positions[end_name]]
            patient = values[positions[patient_name]]
            if _is_null(start_raw):
                start_raw = None
            if _is_null(end_raw):
                end_raw = None
            if _is_null(patient):
                patient = None
            if start_raw is None and end_raw is None and patient is None:
                report["blank_slots_skipped"] += 1
                continue
            if _is_empty_room(patient):
                report["empty_room_intervals_skipped"] += 1
                continue
            try:
                start = _minutes(start_raw)
                end = _minutes(end_raw)
                if start is None or end is None or patient is None:
                    raise ValueError("incomplete interval or patient alias")
                if not (0 <= start < end <= 1440):
                    raise ValueError("interval must satisfy 0 <= start < end <= 1440")
            except (TypeError, ValueError) as exc:
                report["invalid_intervals"].append({
                    "row": row_number, "slot": slot, "reason": str(exc)
                })
                continue
            intervals.append({
                "study_day": day,
                "room_alias": str(room),
                "patient_alias": str(patient),
                "slot": slot,
                "start_minute": round(start, 3),
                "end_minute": round(end, 3),
                "duration_minutes": round(end - start, 3),
            })
    wb.close()
    report["intervals_exported"] = len(intervals)
    report["distinct_rooms"] = len(rooms)
    report["study_days"] = sorted(days)
    report["study_day_count"] = len(days)
    report["quality_status"] = "review_required" if report["invalid_intervals"] else "parsed_with_limits"
    return intervals, report


def daily_occupancy_metrics(intervals, study_days=None):
    """Summarize observed room occupancy, retaining explicitly observed zero days.

    study_days should come from source rows, not be inferred by filling gaps
    between minimum and maximum day numbers: missing study days are not evidence
    of zero occupancy.
    """
    by_day = {}
    for item in intervals:
        by_day.setdefault(item["study_day"], []).append(item)

    days = set(by_day)
    if study_days is not None:
        days.update(study_days)

    summaries = []
    for day in sorted(days):
        rows = by_day.get(day, [])
        events = []
        room_intervals = {}
        for item in rows:
            room = item["room_alias"]
            room_intervals.setdefault(room, []).append(
                (item["start_minute"], item["end_minute"])
            )
            # End events sort before start events at the same minute.
            events.append((item["start_minute"], 1, room))
            events.append((item["end_minute"], -1, room))
        # Merge overlapping intervals per room to avoid double-counting room-hours.
        room_minutes = {}
        for room, spans in room_intervals.items():
            merged_minutes = 0.0
            start, end = sorted(spans)[0]
            for next_start, next_end in sorted(spans)[1:]:
                if next_start <= end:
                    end = max(end, next_end)
                else:
                    merged_minutes += end - start
                    start, end = next_start, next_end
            merged_minutes += end - start
            room_minutes[room] = merged_minutes
        room_active_counts = {}
        active_rooms = peak = 0
        for minute, delta, room in sorted(events, key=lambda event: (event[0], event[1])):
            previous = room_active_counts.get(room, 0)
            current = previous + delta
            if previous == 0 and current > 0:
                active_rooms += 1
            elif previous > 0 and current == 0:
                active_rooms -= 1
            room_active_counts[room] = current
            peak = max(peak, active_rooms)
        total_room_minutes = sum(room_minutes.values())
        observed_rooms = len({item["room_alias"] for item in rows})
        summaries.append({
            "study_day": day,
            "occupied_intervals": len(rows),
            "rooms_with_occupancy": observed_rooms,
            "occupied_room_hours": round(total_room_minutes / 60, 3),
            "mean_concurrent_occupied_rooms": round(total_room_minutes / 1440, 4),
            "peak_concurrent_occupied_rooms": peak,
            "capacity_denominator_available": False,
        })
    return summaries


def prepare(workbook_path, output_dir):
    """Export normalized room intervals, daily metrics, and a quality report."""
    intervals, report = read_intervals(workbook_path)
    daily = daily_occupancy_metrics(intervals, study_days=report["study_days"])
    os.makedirs(output_dir, exist_ok=True)
    fields = ["study_day", "room_alias", "patient_alias", "slot",
              "start_minute", "end_minute", "duration_minutes"]
    with open(os.path.join(output_dir, "room_intervals.csv"), "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(intervals)
    daily_fields = ["study_day", "occupied_intervals", "rooms_with_occupancy",
                    "occupied_room_hours", "mean_concurrent_occupied_rooms",
                    "peak_concurrent_occupied_rooms", "capacity_denominator_available"]
    with open(os.path.join(output_dir, "daily_occupancy_metrics.csv"), "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=daily_fields)
        writer.writeheader()
        writer.writerows(daily)
    report["daily_metrics_exported"] = len(daily)
    report["daily_metrics_definition"] = "Observed room-hours and concurrent occupied rooms; no capacity denominator."
    with open(os.path.join(output_dir, "ingestion_report.json"), "w", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
    return report
