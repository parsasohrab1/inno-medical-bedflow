"""Train leakage-safe ICU bed-capacity baselines on RKI/DIVI daily data."""
from bestflow.artifacts import artifact_root
from bestflow.prepare_icu import DATA, NATIONAL
import argparse
import json
import os
from pathlib import Path

import pandas as pd


TARGETS = {
    "occupied_adult_icu_beds": "intensivbetten_belegt",
    "free_adult_icu_beds": "intensivbetten_frei",
}
STRATEGIES = ("persistence", "trailing_mean_7", "seasonal_naive_7", "simple_exponential_smoothing")


def _ses(history):
    best = None
    for alpha_step in range(1, 10):
        alpha = alpha_step / 10
        level = float(history[0])
        errors = []
        for actual in history[1:]:
            errors.append(float(actual) - level)
            level = alpha * float(actual) + (1 - alpha) * level
        mae = sum(abs(x) for x in errors) / len(errors) if errors else float("inf")
        candidate = (mae, alpha, level)
        if best is None or candidate[0] < best[0]:
            best = candidate
    return best[1], best[2]


def _forecast(history, strategy, horizon):
    if strategy == "persistence":
        return [float(history[-1])] * horizon
    if strategy == "trailing_mean_7":
        return [sum(history[-7:]) / 7] * horizon
    if strategy == "seasonal_naive_7":
        return [float(history[-7 + (i % 7)]) for i in range(horizon)]
    if strategy == "simple_exponential_smoothing":
        _, level = _ses(history)
        return [level] * horizon
    raise ValueError("Unknown strategy: " + strategy)


def _metrics(actual, predicted):
    errors = [float(a) - float(p) for a, p in zip(actual, predicted)]
    return {
        "mae": sum(abs(x) for x in errors) / len(errors),
        "rmse": (sum(x * x for x in errors) / len(errors)) ** 0.5,
        "n_forecasts": len(errors),
    }


def _backtest(values, initial_train=365, horizon=7, step=28):
    rows = []
    for origin in range(initial_train, len(values) - horizon + 1, step):
        history, actual = values[:origin], values[origin:origin + horizon]
        for strategy in STRATEGIES:
            predicted = _forecast(history, strategy, horizon)
            rows.append({
                "origin_index": origin,
                "strategy": strategy,
                "actual": actual,
                "predicted": predicted,
            })
    summary = []
    for strategy in STRATEGIES:
        pairs = [row for row in rows if row["strategy"] == strategy]
        actual = [v for row in pairs for v in row["actual"]]
        predicted = [v for row in pairs for v in row["predicted"]]
        summary.append({"strategy": strategy, **_metrics(actual, predicted),
                        "origins": len(pairs)})
    return summary


def train(input_path, output_path, horizon=7, initial_train=365, step=28):
    frame = pd.read_csv(input_path)
    required = {"datum", "bundesland_id", "behandlungsgruppe", *TARGETS.values()}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))
    frame["datum"] = pd.to_datetime(frame["datum"], errors="raise")
    national_adults = frame[
        (frame["bundesland_id"] == 0) &
        (frame["behandlungsgruppe"] == "Erwachsene")
    ].sort_values("datum")
    if national_adults.empty:
        raise ValueError("No Germany-wide adult ICU rows found")
    if national_adults["datum"].duplicated().any():
        raise ValueError("Duplicate daily observations in national adult series")
    expected = pd.date_range(national_adults["datum"].min(),
                             national_adults["datum"].max(), freq="D")
    observed = pd.DatetimeIndex(national_adults["datum"])
    if not observed.equals(expected):
        raise ValueError("National adult series is not daily and contiguous; no gap filling is performed")
    if len(national_adults) <= initial_train + horizon:
        raise ValueError("Not enough daily observations for requested chronological backtest")

    models, summaries = {}, {}
    for key, column in TARGETS.items():
        if national_adults[column].isna().any():
            raise ValueError("Missing values in target " + column)
        values = [float(v) for v in national_adults[column]]
        summary = _backtest(values, initial_train, horizon, step)
        winner = min(summary, key=lambda row: (row["mae"], row["strategy"]))
        predictions = _forecast(values, winner["strategy"], horizon)
        models[key] = {
            "source_column": column,
            "strategy": winner["strategy"],
            "selected_by": "lowest pooled rolling-origin MAE",
            "validation_mae": round(winner["mae"], 6),
            "validation_rmse": round(winner["rmse"], 6),
            "validation_forecasts": winner["n_forecasts"],
            "validation_origins": winner["origins"],
            "last_observed": values[-1],
            "last_observed_date": national_adults["datum"].iloc[-1].date().isoformat(),
            "forecast_dates": pd.date_range(national_adults["datum"].iloc[-1] + pd.Timedelta(days=1),
                                            periods=horizon, freq="D").strftime("%Y-%m-%d").tolist(),
            "forecast": [round(max(0.0, float(v)), 2) for v in predictions],
            "training_observations": len(values),
        }
        summaries[key] = summary

    latest = national_adults.iloc[-1]
    artifact = {
        "artifact_type": "bestflow_rki_icu_capacity_baseline",
        "source": {
            "title": "Intensivkapazitäten und COVID-19-Intensivbettenbelegung in Deutschland",
            "publisher": "Robert Koch-Institut (RKI), in cooperation with DIVI",
            "doi": "10.5281/zenodo.7798669",
            "record": "https://zenodo.org/records/7798669",
            "license": "CC BY 4.0; attribute Robert Koch-Institut",
            "aggregation": "Germany-wide, adult treatment group",
            "period": [expected[0].date().isoformat(), expected[-1].date().isoformat()],
        },
        "training": {
            "method": "expanding-window rolling-origin evaluation; selected strategy refit on all observations",
            "initial_train_days": initial_train,
            "forecast_horizon_days": horizon,
            "step_days": step,
            "rolling_origins": len(range(initial_train, len(national_adults) - horizon + 1, step)),
            "daily_observations": len(national_adults),
            "no_random_split": True,
            "no_missing_days_imputed": True,
        },
        "latest_observed": {
            "date": latest["datum"].date().isoformat(),
            "occupied_adult_icu_beds": int(latest["intensivbetten_belegt"]),
            "free_adult_icu_beds": int(latest["intensivbetten_frei"]),
            "covid_icu_patients": int(latest["faelle_covid_aktuell"]),
            "reporting_icu_units": int(latest["anzahl_meldebereiche"]),
            "units_reporting_staff_constraints": None if pd.isna(latest["einschraenkung_personal"]) else int(latest["einschraenkung_personal"]),
        },
        "models": models,
        "validation_summary": summaries,
        "limitations": [
            "Historical retrospective national aggregate data from 2020-03-20 through 2023-04-04; not current live capacity.",
            "The series is Germany-wide adult ICU data, not hospital- or ward-level operational capacity.",
            "Occupied and free beds are all-cause ICU capacity measures, not COVID-only counts.",
            "Reported staff constraints count ICU reporting units, not missing nurses or staffing hours.",
            "No patient-level records, staffing rosters, acuity, or staffed-bed denominators are available.",
            "The selected baselines are retrospective forecasting experiments, not prospective or clinical validation.",
        ],
    }
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as stream:
        json.dump(artifact, stream, indent=2, ensure_ascii=False)
    return artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    historical = DATA / "raw/rki_icu/2023-04-04" / NATIONAL
    legacy = artifact_root() / "rki_icu" / NATIONAL
    parser.add_argument("--input", default=str(historical if historical.exists() else legacy))
    parser.add_argument("--out", default=str(artifact_root() / "rki_icu/trained_model.json"))
    parser.add_argument("--horizon", type=int, default=7)
    parser.add_argument("--initial-train", type=int, default=365)
    parser.add_argument("--step", type=int, default=28)
    args = parser.parse_args()
    artifact = train(args.input, args.out, args.horizon, args.initial_train, args.step)
    print(json.dumps({"artifact": args.out, "training": artifact["training"],
                      "models": artifact["models"], "validation_summary": artifact["validation_summary"]},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
