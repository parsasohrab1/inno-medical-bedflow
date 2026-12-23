# New York hospital bed counts (HERDS)

Source: New York State Department of Health, [archived HERDS facility survey](https://health.data.ny.gov/d/jw46-jpb7), [Open NY terms](https://data.ny.gov/download/77gx-ii52/application/pdf). Retrieved 2026-12-22. These historical aggregate counts are preliminary and subject to revisions.

| Compressed CSV | Facility-days | Distinct PFIs | Report dates | Range |
|---|---:|---:|---:|---|
| beds_2022.csv.gz | 58025 | 199 | 293 | 2022-01-01 to 2022-12-30 |
| beds_2025.csv.gz | 39744 | 207 | 192 | 2025-01-02 to 2025-10-06 |

Selected seven fields from [the CSV endpoint](https://health.data.ny.gov/resource/jw46-jpb7.csv) for the two indicated calendar years, sorted by date then facility, compressed as gzip. No imputation. Keep facility_pfi as text. Use as_of_date and facility_pfi as the joint key. facility_name is descriptive. Staffed/occupied pairs are total_staffed_acute_care and total_staffed_acute_care_1 for acute care, total_staffed_icu_beds_1 and total_staffed_icu_beds_3 for ICU. Do not sum categories. These are counts of beds across diagnoses, not counts of COVID patients.

From an editable install:

```python
from bestflow.data.ny_herds import continuous_windows
windows = continuous_windows(2022, "000583", "icu")
print([len(w) for w in windows])
```

The loader splits at calendar gaps and zero capacity. In January–March 2022, 148 ICU and 180 acute-care facility series have 90 consecutive positive-capacity days. No individual stay intervals are present. Use for aggregate research only. Do not fabricate stays for ward_replay.

SHA-256 of compressed files:
- 2022: 976e940f171e9f06c31ba7c148159c5ba0ffc8de9fa27c1235d51e44d82762d7
- 2025: c32590f8fed50180e68d8f3481d1173b911dae1f102db877da14e142a33e1392

[Trained occupancy models, evaluation and usage](../../../docs/NY_BEDS.md)
