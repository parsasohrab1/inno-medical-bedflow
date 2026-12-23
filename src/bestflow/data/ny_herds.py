"""Read archived NY hospital bed counts without treating reporting gaps as zero."""
import csv
import gzip
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / "data/external/ny_herds"


def observations(year, folder=ROOT):
    if year not in (2022, 2025):
        raise ValueError("Available years: 2022 and 2025")
    seen = set()
    with gzip.open(folder / f"beds_{year}.csv.gz", "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            day = datetime.fromisoformat(row["as_of_date"]).date()
            pfi = row["facility_pfi"]
            if day.year != year or not pfi or (pfi, day) in seen:
                raise ValueError("Invalid or duplicate facility-day")
            seen.add((pfi, day))
            for unit, key, used in (
                ("acute", "total_staffed_acute_care", "total_staffed_acute_care_1"),
                ("icu", "total_staffed_icu_beds_1", "total_staffed_icu_beds_3"),
            ):
                beds, occupied = int(row[key]), int(row[used])
                if not 0 <= occupied <= beds:
                    raise ValueError("Invalid occupancy")
                yield dict(date=day, facility=pfi, name=row["facility_name"], unit=unit,
                           beds=beds, occupied=occupied)


def continuous_windows(year, facility, unit, folder=ROOT):
    """Split at missing calendar days and zero staffed capacity."""
    window = []
    for row in observations(year, folder):
        if row["facility"] != facility or row["unit"] != unit:
            continue
        if window and (not row["beds"] or row["date"] != window[-1]["date"] + timedelta(days=1)):
            yield window
            window = []
        if row["beds"]:
            window.append(row)
    if window:
        yield window
