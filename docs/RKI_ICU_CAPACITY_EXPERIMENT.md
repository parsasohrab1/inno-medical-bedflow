# RKI/DIVI ICU Capacity Intelligence Experiment

## Source and provenance

- Source: Robert Koch-Institut (RKI), in cooperation with the German Interdisciplinary Association for Intensive Care and Emergency Medicine (DIVI).
- Dataset: *Intensivkapazitäten und COVID-19-Intensivbettenbelegung in Deutschland*.
- DOI: https://doi.org/10.5281/zenodo.7798669
- Record: https://zenodo.org/records/7798669
- License: CC BY 4.0. Attribute Robert Koch-Institut.
- Input used: \`Intensivregister_Deutschland_Kapazitaeten.csv\`, uploaded dataset snapshot.

## Data preparation

The national adult series is selected using \`bundesland_id == 0\` and \`behandlungsgruppe == "Erwachsene"\`. It contains 1,111 consecutive daily observations from 2020-03-20 through 2023-04-04. No missing dates or target values were imputed.

Forecast targets:
- \`intensivbetten_belegt\`: occupied adult ICU beds, regardless of treatment cause.
- \`intensivbetten_frei\`: free operational adult ICU beds.

The data are national aggregates, not hospital- or ward-level records.

## Training and evaluation

- Four transparent baselines: persistence, trailing 7-day mean, seasonal naive with a 7-day lag, and simple exponential smoothing.
- Expanding-window rolling-origin evaluation.
- Initial training window: 365 days.
- Forecast horizon: 7 days.
- Origin step: 28 days.
- 27 chronological origins, 189 out-of-sample forecast points per target.
- Model selected separately for each target by pooled rolling-origin MAE, then refit on the full observed series.
- No random train/test split and no date interpolation.

## Results

| Target | Selected baseline | MAE (beds) | RMSE (beds) |
|---|---:|---:|---:|
| Occupied adult ICU beds | Seasonal naive (7-day) | 158.709 | 214.130 |
| Free adult ICU beds | Seasonal naive (7-day) | 137.270 | 185.686 |

The selected models use the value observed seven days earlier as the corresponding forecast for each day in the 7-day horizon.

Latest source observation is 2023-04-04: 17,742 occupied adult ICU beds, 2,628 free adult ICU beds, 956 COVID-19 ICU patients, and 1,251 reporting ICU units. These are historical source values, not current conditions.

## Important interpretation limits

- The source snapshot ends on 2023-04-04. Forecast dates in the artifact are a historical reconstruction (2023-04-05 through 2023-04-11), not a current forecast.
- Occupied and free beds are all-cause ICU capacity measures, not COVID-only counts.
- \`einschraenkung_personal\` counts reporting ICU units that report a staffing-related operating restriction. It is not a count of missing nurses, staffing hours, or individual staff.
- National aggregates cannot be used to infer local hospital or ward capacity.
- No patient-level records, staffing rosters, acuity, or staffed-bed denominators are included.
- This retrospective baseline is not prospective validation, clinical decision support, a safe-staffing model, or a production service.

## Reproduction

Place the original CSV at:
\`data/processed/rki_icu/Intensivregister_Deutschland_Kapazitaeten.csv\`

Then run:
\`python scripts/train_rki_icu.py\`

The generated artifact is written to \`data/processed/rki_icu/trained_model.json\`; this directory is ignored by Git and raw data/model artifacts are not committed.
