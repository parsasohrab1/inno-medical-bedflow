# External Dataset: University of Utah ADT Room Occupancy

## Purpose

This document records a candidate external dataset for evaluating the bed-occupancy and patient-flow pipeline beyond the repository's synthetic-data experiments. Adding this reference does **not** by itself validate the model or change the project's Technology Readiness Level (TRL).

## Source

- Repository: The Hive Research Data Repository, University of Utah
- Record: https://hive.utah.edu/records/en89r-kqb67
- DOI: https://doi.org/10.7278/S50d-6wz0-jk8j
- Dataset title: *Admission Discharge Transfer (ADT) Room Occupancy Data from the University of Utah and Veterans Affairs from the CDC-funded Granular Modeling Project*
- Files listed by the source:
  - `ADT_UU_redacted.xlsx`
  - `RUBIN-3_readme20240104.txt`
- Study period listed by the repository: 2018-01-01 through 2018-12-31
- License displayed on the repository record: CC BY-NC (the accompanying README does not specify a version). Review the source record and license terms before reuse or redistribution; provide attribution and do not use commercially under this license.

The repository describes the data as room occupancy/non-occupancy information from University of Utah hospital wards, compiled from multiple sources including study staff and harvested EHR data. Dates were redacted and replaced with study-day indices (1-n), and the data were transformed from long to wide format.

## Repository placement

Download the source files directly from the dataset record. Keep the downloaded originals out of Git unless redistribution rights and repository policy have been explicitly reviewed.

Suggested local layout:

```text
data/
  external/
    utah_adt/
      ADT_UU_redacted.xlsx
      RUBIN-3_readme20240104.txt
  processed/
    utah_adt/
docs/
  EXTERNAL_DATASET.md
```

Do not commit patient-level or otherwise sensitive data. Preserve the original source files unchanged locally and record checksums in the experiment notes if the files are used.

## Required schema review before integration

The source landing page does not establish that the workbook contains the exact fields expected by this project. Before writing an adapter, inspect the README and workbook and document:

1. Sheet names, row/column layout, data dictionary, and units.
2. How study days map to observations and whether consecutive days are represented.
3. Which columns identify wards, rooms, occupancy state, and any admission/discharge/transfer events.
4. Whether the workbook supports reconstructing daily occupied-bed counts by ward.
5. Whether staffed/available bed capacity is supplied. Do not infer capacity from observed room counts without documenting and validating that assumption.
6. Missing values, exclusions, duplicate records, and any de-identification or aggregation constraints.

If the workbook only supports room occupancy states and not complete patient-level ADT events, use it only for the occupancy tasks it can validly support. Do not claim that it validates length-of-stay prediction, discharge-candidate ranking, or event-level flow forecasting unless the required labels and timestamps are actually present.

## Integration and evaluation plan

1. Download the two files from the source record and review the README.
2. Create a reproducible data dictionary and a documented mapping to the project's internal schema. Keep source study-day indices; do not attempt to re-identify dates.
3. Build a separate ingestion/validation path for this dataset. Do not silently mix it with synthetic training or test data.
4. Define time-ordered train/validation/test splits. Prevent leakage across adjacent time windows and report the limited one-year study period.
5. Compare occupancy forecasts with a persistence baseline and report MAE (and any additional metrics justified by the data).
6. Evaluate high-occupancy alerts only after defining capacity and an operational threshold from supported source fields. Report precision, recall, and the threshold.
7. Document limitations, provenance, license compliance, and reproducible preprocessing.

## TRL and claims

The repository currently documents its experiments as synthetic-data validation at TRL 4. Identifying or downloading this external dataset does not establish TRL 5. A defensible TRL 5 claim requires successful integration and evaluation using relevant operational data, documented data/label suitability, and validation in a relevant environment with appropriate domain-stakeholder review. This public, de-identified, historical dataset may support an intermediate external-data evaluation, but it is not a substitute for a prospective or operational hospital pilot.

## Data governance

- Follow the dataset's CC BY-NC 3.0 terms and cite the dataset creators/source.
- Do not attempt re-identification.
- Do not upload sensitive or restricted source data to this repository.
- Obtain institutional, legal, privacy, and data-owner approvals before using any additional hospital data.
- Keep synthetic-data results clearly distinguished from external-dataset results.

## Downloaded source files (2026-12-22)

The two files were downloaded from the official The Hive record and placed under `data/external/utah_adt/`:

- `ADT_UU_redacted.xlsx` (60,574 bytes; SHA-256: `BED4F0DF31FB1E3E0A0B7E9F5A5F7FE00E7D6EBA36475CCC064AD5AF644641AA`)
- `RUBIN-3_readme20240104.txt` (6,152 bytes; SHA-256: `67E0A3933F5E4150FCF1D4C874E008C26A089A0F71DF79D75D2891218C6A3B93`)

Initial workbook inspection shows one sheet (`Sheet1`), 11 columns (`RoomAlias`, `StudyDay`, three start/end time and patient-alias slots), and 1,120 data rows. The workbook is wide-format room occupancy data, not a conventional event-level ADT table with explicit ward and event-type columns. The accompanying README describes a different filename and reports 360 rows for a file named `SensorData_Phase2.csv`; this does not match the downloaded workbook's filename or observed row count. Resolve this source-documentation discrepancy before building the ingestion adapter. Excel time values appear as times anchored to 1899-12-30; treat them as time-of-day values, not real calendar dates. The source README states that study dates were removed and replaced by study-day indices and that patient identifiers are aliases; values with a `PAT-9xx` prefix indicate empty-room/non-occupancy records.

The raw source files are retained unchanged. No transformation, model training, or performance evaluation has been performed on them yet. Do not infer staffed bed capacity, ward grouping, or actual calendar dates from these files.
