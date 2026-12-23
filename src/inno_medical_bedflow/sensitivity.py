"""Sensitivity checks and robustness summaries for Utah room-occupancy forecasts."""
import csv
import json
import math
import os

from . import baseline

CONFIGURATIONS = (
    {"initial_train": 21, "horizon": 3, "step": 3},
    {"initial_train": 21, "horizon": 7, "step": 7},
    {"initial_train": 28, "horizon": 7, "step": 7},
    {"initial_train": 35, "horizon": 7, "step": 7},
    {"initial_train": 21, "horizon": 14, "step": 7},
)


def summarize_by_horizon(records):
    """Aggregate errors separately for each forecast lead (1 = next StudyDay)."""
    groups = {}
    for record in records:
        key = (record["target"], record["strategy"], int(record["horizon"]))
        groups.setdefault(key, []).append(record)
    results = []
    for (target, strategy, horizon), subset in sorted(groups.items()):
        errors = [float(row["predicted"]) - float(row["actual"]) for row in subset]
        results.append({
            "target": target, "strategy": strategy, "horizon": horizon,
            "n_forecasts": len(subset),
            "mae": round(sum(abs(error) for error in errors) / len(errors), 6),
            "rmse": round(math.sqrt(sum(error * error for error in errors) / len(errors)), 6),
            "bias": round(sum(errors) / len(errors), 6),
        })
    return results


def summarize_origin_stability(records):
    """Measure strategy error and winner frequency independently at each origin."""
    groups = {}
    for record in records:
        key = (record["target"], record["origin_study_day"], record["strategy"])
        groups.setdefault(key, []).append(float(record["absolute_error"]))
    origin_rows = [
        {
            "target": target, "origin_study_day": origin, "strategy": strategy,
            "n_forecasts": len(errors),
            "origin_mae": round(sum(errors) / len(errors), 6),
        }
        for (target, origin, strategy), errors in sorted(groups.items())
    ]

    by_target_origin = {}
    for row in origin_rows:
        by_target_origin.setdefault((row["target"], row["origin_study_day"]), []).append(row)
    wins = {}
    origin_winners = []
    for (target, origin), rows in sorted(by_target_origin.items()):
        best = min(row["origin_mae"] for row in rows)
        winners = sorted(row["strategy"] for row in rows if math.isclose(row["origin_mae"], best, abs_tol=1e-12))
        origin_winners.append({
            "target": target, "origin_study_day": origin,
            "winning_strategies": winners, "best_origin_mae": round(best, 6),
        })
        for row in rows:
            key = (target, row["strategy"])
            state = wins.setdefault(key, {"wins": 0, "origins": 0})
            state["origins"] += 1
            if row["strategy"] in winners:
                state["wins"] += 1 / len(winners)

    summary = []
    for target in sorted({row["target"] for row in origin_rows}):
        for strategy in sorted({row["strategy"] for row in origin_rows if row["target"] == target}):
            subset = [r["origin_mae"] for r in origin_rows
                      if r["target"] == target and r["strategy"] == strategy]
            if not subset:
                continue
            mean = sum(subset) / len(subset)
            variance = sum((value - mean) ** 2 for value in subset) / len(subset)
            state = wins[(target, strategy)]
            summary.append({
                "target": target, "strategy": strategy, "origin_count": len(subset),
                "mean_origin_mae": round(mean, 6),
                "std_origin_mae": round(math.sqrt(variance), 6),
                "min_origin_mae": round(min(subset), 6),
                "max_origin_mae": round(max(subset), 6),
                "win_equivalents": round(state["wins"], 6),
                "win_rate": round(state["wins"] / state["origins"], 6),
            })
    return {"origin_results": origin_rows, "origin_winners": origin_winners,
            "stability_results": summary}


def evaluate_sensitivity(rows, configurations=CONFIGURATIONS):
    """Compare configurations and preserve lead-time and origin-level metrics."""
    results, horizon_results = [], []
    origin_results, origin_winners, stability_results = [], [], []
    for config in configurations:
        report = baseline.rolling_origin_backtest(
            rows, initial_train=config["initial_train"],
            horizon=config["horizon"], step=config["step"],
        )
        ses_alpha_by_target = {}
        for target in baseline.TARGETS:
            ses_alpha_by_target[target] = sorted({
                round(record["ses_alpha"], 2) for record in report["forecasts"]
                if record["target"] == target and record["strategy"] == "simple_exponential_smoothing"
            })
        metadata = {
            "initial_train_days": config["initial_train"],
            "horizon_days": config["horizon"],
            "step_days": config["step"],
            "origin_count": report["origin_count"],
        }
        for metric in report["summary"]:
            results.append({
                **metadata, **metric,
                "ses_alpha_values": ses_alpha_by_target[metric["target"]]
                if metric["strategy"] == "simple_exponential_smoothing" else [],
            })
        for metric in summarize_by_horizon(report["forecasts"]):
            horizon_results.append({**metadata, **metric})
        stability = summarize_origin_stability(report["forecasts"])
        origin_results.extend({**metadata, **row} for row in stability["origin_results"])
        origin_winners.extend({**metadata, **row} for row in stability["origin_winners"])
        stability_results.extend({**metadata, **row} for row in stability["stability_results"])

    return {
        "method": "configuration sensitivity using expanding-window rolling-origin backtests",
        "study_day_count": len(rows), "configurations": [dict(c) for c in configurations],
        "results": results, "horizon_results": horizon_results,
        "origin_results": origin_results, "origin_winners": origin_winners,
        "stability_results": stability_results,
        "interpretation_limits": [
            "Different configurations evaluate different forecast origins and horizons; scores are not directly interchangeable.",
            "Horizon 1 is the next observed StudyDay after each origin; it is not a calendar-day label.",
            "Bias is mean(predicted - actual): positive means over-forecasting and negative means under-forecasting.",
            "Origin win rate is the fraction of origins on which a strategy ties for the lowest origin MAE; ties share one win.",
            "Origin-level MAE is averaged over the configured forecast horizon; it does not compare individual leads.",
            "The number of origins is small and the study-relative day index is not a calendar date.",
            "SES alpha values are selected within each training window by chronological inner validation; no future test rows are used.",
            "Only observed Utah room occupancy is evaluated; no ward or staffed-bed capacity is available.",
        ],
    }


def write_sensitivity(report, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "sensitivity_report.json"), "w", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
    fields = ["initial_train_days", "horizon_days", "step_days", "origin_count",
              "target", "strategy", "n_forecasts", "mae", "rmse", "ses_alpha_values"]
    with open(os.path.join(output_dir, "sensitivity_summary.csv"), "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in report["results"]:
            output = dict(row)
            output["ses_alpha_values"] = ";".join(str(v) for v in row["ses_alpha_values"])
            writer.writerow(output)
    horizon_fields = ["initial_train_days", "horizon_days", "step_days", "origin_count",
                      "target", "strategy", "horizon", "n_forecasts", "mae", "rmse", "bias"]
    with open(os.path.join(output_dir, "sensitivity_horizon_summary.csv"), "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=horizon_fields)
        writer.writeheader()
        writer.writerows(report["horizon_results"])
    origin_fields = ["initial_train_days", "horizon_days", "step_days", "origin_count",
                     "target", "origin_study_day", "strategy", "n_forecasts", "origin_mae"]
    with open(os.path.join(output_dir, "sensitivity_origin_summary.csv"), "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=origin_fields)
        writer.writeheader()
        writer.writerows(report["origin_results"])
    stability_fields = ["initial_train_days", "horizon_days", "step_days", "origin_count",
                        "target", "strategy", "mean_origin_mae",
                        "std_origin_mae", "min_origin_mae", "max_origin_mae",
                        "win_equivalents", "win_rate"]
    with open(os.path.join(output_dir, "sensitivity_stability_summary.csv"), "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=stability_fields)
        writer.writeheader()
        writer.writerows(report["stability_results"])
