# Utah workbook ingestion

This is a deliberately narrow first integration step for the public University of Utah room-occupancy workbook. It extracts within-study-day room intervals; it does not turn the source into patient-level admission/discharge events.

## Run

Install dependencies and run:

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m inno_medical_bedflow prepare-utah
```

Optional paths:

```bash
PYTHONPATH=src python -m inno_medical_bedflow prepare-utah \
  --input data/external/utah_adt/ADT_UU_redacted.xlsx \
  --out data/processed/utah_adt
```

Outputs:
- `room_intervals.csv`: one row per valid, non-empty room occupancy interval.
- `daily_occupancy_metrics.csv`: per-study-day occupied room-hours (overlapping intervals within a room are unioned), rooms with any occupancy, mean concurrent occupied rooms, and peak concurrent occupied rooms.
- `ingestion_report.json`: source sheet, observed headers, row counts, distinct room/day counts, skipped empty-room slots, invalid interval details, and daily metric count.

## Interpretation and safeguards

- `StudyDay` remains an anonymized study-day index; no calendar dates are reconstructed.
- `PAT-9xx` aliases are treated as the source README's empty-room/non-occupancy marker and excluded from occupied intervals.
- Time values are represented as minutes after midnight. Intervals with missing endpoints, unsupported time formats, or non-positive duration are reported as invalid rather than silently repaired.
- The adapter does not infer ward membership, staffed/available capacity, or patient clinical readiness.
- Multiple interval slots in one room/day are retained separately. The adapter does not merge overlaps or deduplicate patient aliases.
- The output is an intermediate occupancy representation, not an ADT event table and not yet a model input.

## Validation

Synthetic workbook unit tests are in `tests/test_utah.py`. They cover interval extraction, empty-room marker handling, invalid intervals, and output files.

The actual source workbook should be run through the CLI in an environment with the downloaded file present. Review `ingestion_report.json` and resolve every invalid row before any downstream evaluation. Do not report forecasting performance or TRL 5 from ingestion alone.
