"""Fit leakage-safe daily room-occupancy baselines on the public Utah ADT dataset."""
from bestflow.artifacts import artifact_root
import argparse
import json
import os
from inno_medical_bedflow import baseline


def train(input_path, output_path, horizon=7, initial_train=28, step=7):
    rows = baseline.read_daily_metrics(input_path)
    ordered = sorted(rows, key=lambda row: row["study_day"])
    report = baseline.rolling_origin_backtest(
        ordered, initial_train=initial_train, horizon=horizon, step=step
    )
    models = {}
    for target in baseline.TARGETS:
        candidates = [r for r in report["summary"] if r["target"] == target]
        winner = min(candidates, key=lambda row: (row["mae"], row["strategy"]))
        history = [float(row[target]) for row in ordered]
        model = {"strategy": winner["strategy"]}
        if winner["strategy"] == "simple_exponential_smoothing":
            alpha = baseline._select_ses_alpha(history)
            level = baseline._ses_level(history, alpha)
            predictions = [level] * horizon
            model.update({"alpha": alpha, "final_level": round(level, 6)})
        else:
            predictions = baseline._forecast(history, winner["strategy"], horizon)
        model.update({
            "selected_by": "lowest rolling-origin MAE",
            "validation_mae": winner["mae"],
            "validation_rmse": winner["rmse"],
            "validation_forecasts": winner["n_forecasts"],
            "last_observed": history[-1],
            "forecast": [round(float(value), 4) for value in predictions],
            "training_observations": len(history),
        })
        models[target] = model

    artifact = {
        "artifact_type": "bestflow_real_data_room_occupancy_baseline",
        "source": {
            "title": "University of Utah ADT Room Occupancy Data",
            "record": "https://hive.utah.edu/records/en89r-kqb67",
            "doi": "10.7278/S50d-6wz0-jk8j",
            "license": "CC BY-NC (see source record and accompanying README)",
            "study_day_range": [ordered[0]["study_day"], ordered[-1]["study_day"]],
        },
        "training": {
            "method": "expanding-window rolling-origin model selection, then refit on all observed StudyDays",
            "initial_train_days": initial_train,
            "forecast_horizon_days": horizon,
            "step_days": step,
            "study_days": len(ordered),
            "no_random_split": True,
            "no_missing_days_imputed": True,
        },
        "models": models,
        "validation_summary": report["summary"],
        "limitations": [
            "This is room-occupancy forecasting, not patient-level ADT event prediction.",
            "No ward mapping or staffed-bed capacity is available; occupancy percentages cannot be computed.",
            "StudyDay is a relative index, not a calendar date or verified weekday.",
            "The short 56-day single-hospital sample limits generalization.",
            "This retrospective experiment is not a prospective hospital pilot or clinical validation.",
        ],
    }
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as stream:
        json.dump(artifact, stream, indent=2, ensure_ascii=False)
    return artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=str(artifact_root() / "utah_adt/daily_occupancy_metrics.csv"))
    parser.add_argument("--out", default=str(artifact_root() / "utah_adt/trained_model.json"))
    parser.add_argument("--horizon", type=int, default=7)
    parser.add_argument("--initial-train", type=int, default=28)
    parser.add_argument("--step", type=int, default=7)
    args = parser.parse_args()
    artifact = train(args.input, args.out, args.horizon, args.initial_train, args.step)
    print(json.dumps({
        "artifact": args.out,
        "study_days": artifact["training"]["study_days"],
        "models": artifact["models"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
