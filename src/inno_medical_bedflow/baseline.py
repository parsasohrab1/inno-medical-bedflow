"""Leakage-safe rolling-origin baselines for observed Utah room occupancy."""
import csv
import json
import math
import os

TARGETS = ("mean_concurrent_occupied_rooms", "peak_concurrent_occupied_rooms")
STRATEGIES = ("persistence", "trailing_mean_7", "lag_7", "simple_exponential_smoothing")
SES_ALPHAS = tuple(i / 10 for i in range(1, 10))


def read_daily_metrics(path):
    with open(path, newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("daily metrics file is empty")
    for row in rows:
        for key in ("study_day", *TARGETS):
            if row.get(key) in (None, ""):
                raise ValueError(f"missing {key} in daily metrics")
            row[key] = int(row[key]) if key == "study_day" else float(row[key])
    return rows


def _ses_level(values, alpha):
    level = float(values[0])
    for value in values[1:]:
        level = alpha * float(value) + (1 - alpha) * level
    return level


def _select_ses_alpha(history):
    """Select alpha by one-step chronological validation within training data only."""
    if len(history) < 8:
        raise ValueError("simple_exponential_smoothing requires at least eight training days")
    scores = []
    for alpha in SES_ALPHAS:
        errors = []
        for end in range(7, len(history)):
            predicted = _ses_level(history[:end], alpha)
            errors.append(abs(float(history[end]) - predicted))
        scores.append((sum(errors) / len(errors), alpha))
    return min(scores)[1]


def _forecast(history, strategy, horizon):
    if strategy == "persistence":
        return [history[-1]] * horizon
    if strategy == "trailing_mean_7":
        mean = sum(history[-7:]) / min(7, len(history))
        return [mean] * horizon
    if strategy == "lag_7":
        if len(history) < 7:
            raise ValueError("lag_7 requires at least seven observed days")
        return [history[-7:][i % 7] for i in range(horizon)]
    if strategy == "simple_exponential_smoothing":
        alpha = _select_ses_alpha(history)
        return [_ses_level(history, alpha)] * horizon
    raise ValueError(f"unknown strategy: {strategy}")


def rolling_origin_backtest(rows, initial_train=28, horizon=7, step=7):
    """Evaluate fixed 1..horizon forecasts at expanding chronological origins."""
    if initial_train < 7 or horizon < 1 or step < 1:
        raise ValueError("initial_train must be >= 7; horizon and step must be positive")
    ordered = sorted(rows, key=lambda row: int(row["study_day"]))
    days = [int(row["study_day"]) for row in ordered]
    if len(set(days)) != len(days):
        raise ValueError("duplicate StudyDay values")
    if any(b != a + 1 for a, b in zip(days, days[1:])):
        raise ValueError("StudyDay values must be consecutive; missing days are not imputed")
    if len(ordered) < initial_train + horizon:
        raise ValueError("not enough observed days for the requested backtest")

    records = []
    origins = range(initial_train, len(ordered) - horizon + 1, step)
    for origin in origins:
        history_rows = ordered[:origin]
        for target in TARGETS:
            history = [float(row[target]) for row in history_rows]
            actuals = [float(row[target]) for row in ordered[origin:origin + horizon]]
            for strategy in STRATEGIES:
                alpha = _select_ses_alpha(history) if strategy == "simple_exponential_smoothing" else None
                predictions = _forecast(history, strategy, horizon)
                for offset, (actual, predicted) in enumerate(zip(actuals, predictions), 1):
                    records.append({
                        "target": target, "strategy": strategy,
                        "origin_study_day": days[origin - 1],
                        "forecast_study_day": days[origin + offset - 1],
                        "horizon": offset, "actual": round(actual, 6),
                        "predicted": round(predicted, 6),
                        "absolute_error": round(abs(actual - predicted), 6),
                        "squared_error": round((actual - predicted) ** 2, 6),
                        "ses_alpha": alpha,
                    })
    if not records:
        raise ValueError("no rolling origins available")
    summary = []
    for target in TARGETS:
        for strategy in STRATEGIES:
            subset = [r for r in records if r["target"] == target and r["strategy"] == strategy]
            mae = sum(r["absolute_error"] for r in subset) / len(subset)
            rmse = math.sqrt(sum(r["squared_error"] for r in subset) / len(subset))
            summary.append({
                "target": target, "strategy": strategy, "n_forecasts": len(subset),
                "mae": round(mae, 6), "rmse": round(rmse, 6),
            })
    return {
        "method": "expanding-window rolling-origin backtest",
        "initial_train_days": initial_train, "horizon_days": horizon, "step_days": step,
        "study_day_count": len(ordered), "origin_count": len(set(r["origin_study_day"] for r in records)),
        "targets": list(TARGETS),
        "limitations": [
            "StudyDay is a study-relative index; lag_7 is a lag benchmark, not a verified weekday pattern.",
            "The source contains room occupancy, not ward-level beds or staffed capacity.",
            "SES alpha is selected by inner one-step chronological validation using training data only.",
            "This small retrospective benchmark is not clinical or operational validation.",
        ],
        "summary": summary, "forecasts": records,
    }


def write_backtest(report, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "baseline_backtest.json"), "w", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
    with open(os.path.join(output_dir, "baseline_backtest_summary.csv"), "w", newline="", encoding="utf-8") as stream:
        fields = ["target", "strategy", "n_forecasts", "mae", "rmse"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(report["summary"])
