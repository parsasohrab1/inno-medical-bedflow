"""Offline evaluation of one ward at a fixed daily census cutoff."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

from . import core


def read_rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != fields:
            raise ValueError(f"Expected columns {fields}")
        for line, row in enumerate(reader, 2):
            if len(row) != len(fields) or any(not x.isascii() or not x.isdecimal() for x in row):
                raise ValueError(f"Invalid unsigned integer row at line {line}")
            yield tuple(map(int, row))


def load_ward(folder):
    daily = []
    for day, beds, occupied in read_rows(folder / "daily.csv", ["day", "beds", "occupied"]):
        if day != len(daily) or beds == 0:
            raise ValueError("Days must start at zero and be consecutive with positive capacity")
        daily.append((beds, occupied))
    stays = []
    for start, end in read_rows(folder / "stays.csv", ["start", "end"]):
        if not start < end <= len(daily):
            raise ValueError("Expected 0 <= start < end <= number of days")
        stays.append(dict(ward="unit", admit=start, discharge=end, los=end-start))
    if not daily or not stays:
        raise ValueError("Both input tables must contain records")
    for day, (_, count) in enumerate(daily):
        if core.census(stays, "unit", day) != count:
            raise ValueError(f"Reference census mismatch on day {day}")
    return daily, stays


def predict(stays, origin):
    # Ongoing stays have no known end or duration at the cutoff.
    history = [p if p["discharge"] <= origin else
               dict(ward="unit", admit=p["admit"], discharge=origin+1)
               for p in stays if p["admit"] <= origin]
    if not any(p["discharge"] <= origin for p in history):
        return None
    return core.forecast_census(history, "unit", origin)


def evaluate(daily, stays, first):
    if not 55 <= first <= len(daily)-8:
        raise ValueError("Need 56 history days and seven observed days after first origin")
    errors = [[] for _ in range(7)]
    skipped = 0
    for origin in range(first, len(daily)-7):
        forecast = predict(stays, origin)
        if forecast is None:
            skipped += 1
            continue
        capacity, baseline = daily[origin]
        for lead, estimate in enumerate(forecast, 1):
            beds, actual = daily[origin+lead]
            errors[lead-1].append((abs(float(estimate)-actual), abs(baseline-actual),
                                   estimate > 0.90*capacity, actual > 0.95*beds))
    metrics = []
    for lead, rows in enumerate(errors, 1):
        tp = sum(1 for _, _, alert, event in rows if alert and event)
        fp = sum(1 for _, _, alert, event in rows if alert and not event)
        fn = sum(1 for _, _, alert, event in rows if not alert and event)
        metrics.append(dict(lead_days=lead, n=len(rows),
                            mae=mean(r[0] for r in rows) if rows else None,
                            persistence_mae=mean(r[1] for r in rows) if rows else None,
                            true_positive=tp, false_positive=fp, false_negative=fn,
                            recall=tp/(tp+fn) if tp+fn else None,
                            precision=tp/(tp+fp) if tp+fp else None))
    return dict(first_origin=first, last_origin=len(daily)-8, days=len(daily),
                origins_scored=len(errors[0]), origins_unavailable=skipped,
                alert_fraction_at_origin=0.90, event_fraction_at_target=0.95,
                by_horizon=metrics, trl_assessment="requires external review")


def example(folder):
    folder.mkdir(parents=True, exist_ok=False)
    pts = [p for p in core.simulate(0) if p["ward"] == "icu"]
    with (folder / "daily.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["day", "beds", "occupied"])
        for day in range(core.DAYS):
            writer.writerow([day, core.WARDS["icu"][0], core.census(pts, "icu", day)])
    with (folder / "stays.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["start", "end"])
        writer.writerows((p["admit"], min(p["discharge"], core.DAYS)) for p in pts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", type=Path, help="Create a new synthetic input directory")
    source.add_argument("--input", type=Path, help="Existing local ward directory")
    parser.add_argument("--first-origin", required=True, type=int)
    args = parser.parse_args()
    folder = args.demo or args.input
    try:
        if args.demo:
            example(folder)
        report = evaluate(*load_ward(folder), args.first_origin)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    report["source"] = "synthetic seed 0" if args.demo else "local input, provenance unverified"
    report["code_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in (Path(__file__), Path(core.__file__))}
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report["origins_scored"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
