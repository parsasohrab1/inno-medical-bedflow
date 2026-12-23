"""Dependency-free hourly forecasting with rolling-origin evaluation."""
from math import ceil, isfinite
from statistics import mean


def _predict(history, model, horizon):
    values = list(history)
    output = []
    for _ in range(horizon):
        if model == "seasonal_naive_168":
            estimate = values[-168]
        elif model == "seasonal_naive_24":
            estimate = values[-24]
        else:
            estimate = mean(values[-24:])
        estimate = max(0.0, estimate)
        output.append(estimate)
        values.append(estimate)
    return output


def _quantile(values, probability):
    ordered = sorted(values)
    return ordered[max(0, ceil(probability * len(ordered)) - 1)]


def forecast_hourly_series(values, *, horizon=24):
    series = list(values)
    if len(series) < 49:
        raise ValueError("At least 49 consecutive hourly observations are required")
    if any(type(v) not in (int, float) or v < 0 or v > 1e308 or not isfinite(v) for v in series):
        raise ValueError("Hourly observations must be finite non-negative numbers up to 1e308")
    if type(horizon) is not int or not 1 <= horizon <= 168:
        raise ValueError("horizon must be an integer between 1 and 168")

    candidates = ["seasonal_naive_24", "moving_average_24"]
    if len(series) >= 336:
        candidates.append("seasonal_naive_168")

    # Evaluate each model at up to 168 chronological one-step forecast origins.
    earliest = 168 if "seasonal_naive_168" in candidates else 48
    first_origin = max(earliest, len(series) - 168)
    errors = {model: [] for model in candidates}
    for origin in range(first_origin, len(series)):
        prefix, actual = series[:origin], series[origin]
        for model in candidates:
            errors[model].append(abs(actual - _predict(prefix, model, 1)[0]))

    mae = {model: round(mean(values), 4) for model, values in errors.items()}
    selected = min(candidates, key=lambda model: (mae[model], model))
    residuals = errors[selected]
    radius = _quantile(residuals, 0.90) if residuals else 0.0
    point = _predict(series, selected, horizon)
    forecast = [round(v, 3) for v in point]
    return {
        "model": selected,
        "horizon_hours": horizon,
        "forecast": forecast,
        "prediction_interval": {
            "level": 0.90,
            "method": "pooled_rolling_origin_one_step_absolute_error",
            "lower": [round(max(0.0, v - radius), 3) for v in point],
            "upper": [round(v + radius, 3) for v in point],
            "absolute_error_radius": round(radius, 3),
        },
        "validation": {
            "method": "rolling_origin_one_step",
            "origins": len(residuals),
            "mae_by_model": mae,
            "selected_model_mae": mae[selected],
            "candidate_models": candidates,
        },
        "observations": len(series),
    }
