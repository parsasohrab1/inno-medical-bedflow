# Official RKI national ICU capacity dataset — immutable 2026-12-22 snapshot

**Source:** Robert Koch-Institut (RKI) / DIVI Intensivregister, *Intensivkapazitäten und Intensivbettenbelegung in Deutschland*, version 2026-12-22.

- Official GitHub repository: https://github.com/robert-koch-institut/Intensivkapazitaeten_und_Intensivbettenbelegung_in_Deutschland
- Exact source file: https://github.com/robert-koch-institut/Intensivkapazitaeten_und_Intensivbettenbelegung_in_Deutschland/blob/main/Intensivregister_Deutschland_Kapazitaeten.csv
- DOI (official citation.cff): https://doi.org/10.5281/zenodo.25528483
- License: **Creative Commons Attribution 4.0 International (CC BY 4.0)**.
- Upstream source version declared in citation.cff: **2026-12-22**.
- Original upstream Git blob SHA-1: `75c6784fdf6f89491397fedadfe0cafb55665e08`.
- BestFlow committed blob SHA-1: `75c6784fdf6f89491397fedadfe0cafb55665e08` (identical original content, not synthesized).
- Snapshot content: 7,407 national daily-group records from 2020-03-20 through 2026-12-22, 2,469 records per treatment group: ERWACHSENE (adult ICU), NICU and PICU.
- Original 18-column CSV retained unchanged as `Intensivregister_Deutschland_Kapazitaeten.csv` with German field names, without resampling or interpolation.
- Unit of observation: national aggregate × date × treatment group, **not** per hospital, ward or patient.

## BestFlow placement and API
`data/external/rki_national/Intensivregister_Deutschland_Kapazitaeten.csv` is the frozen, committed data asset, deliberately distinct from `data/external/rki_icu` (older model/retrospective bundle).
`src/bestflow/data/rki_national.py` validates required fields, aggregates no groups, and exposes `POST /api/v1/rki-national/history` with `group`, `start_date`, `end_date` (up to 366 days). Dashboard: **RKI Germany — actual national ICU registry**.

Example input:
```json
{"group":"ERWACHSENE","start_date":"2026-12-01","end_date":"2026-12-22"}
```
For each daily row `reported_capacity = intensivbetten_belegt + intensivbetten_frei`; reported capacity **does not include** the separately reported emergency reserve or other ICU capacity categories. The reporting area count and gap count are shown separately.

No current hospital-level data, no patient records, no live HIS/EHR feed. The archived full history may have changing definitions/reporting coverage. Treat the observed values as retrospective, not forecasts or availability for current care. CC BY 4.0 attribution should be retained for all redistributed derivatives.
