"""Direct calendar-day ridge forecasts of aggregate occupied beds."""
from collections import defaultdict
from datetime import timedelta

import numpy as np

from bestflow.data.ny_herds import observations

FEATURES = ["intercept", "occupied", "mean_7", "mean_28", "target_weekday_mean", "staffed"]
DAY = timedelta(days=1)


def features(history, origin, lead):
    """History maps dates to (staffed, occupied) for one facility and unit."""
    if not 1 <= lead <= 7:
        raise ValueError("Expected a horizon of 1–7 calendar days")
    beds, current = history[origin]
    if beds <= 0:
        return None
    recent, month, weekday = [], [], []
    for lag in range(28):
        cap, used = history.get(origin - lag * DAY, (0, 0))
        if cap <= 0:
            continue
        month.append(used)
        if lag < 7:
            recent.append(used)
        if (lag + lead) % 7 == 0:
            weekday.append(used)
    if len(month) < 14 or len(recent) < 3 or len(weekday) < 2:
        return None
    return [1, current, sum(recent)/len(recent), sum(month)/len(month),
            sum(weekday)/len(weekday), beds]


def predict(model, history, origin):
    """Return seven expected counts, with None for unsupported leads."""
    output = []
    for lead in range(1, 8):
        x = features(history, origin, lead)
        weights = model[str(lead)]["weights"]
        output.append(None if x is None else max(0.0, float(np.dot(x, weights))))
    return output


def dataset(year):
    groups = defaultdict(dict)
    for row in observations(year):
        groups[row["unit"], row["facility"]][row["date"]] = row["beds"], row["occupied"]
    return groups


def examples(groups, unit, lead):
    rows, facilities = [], set()
    eligible = 0
    for (kind, facility), series in groups.items():
        if kind != unit:
            continue
        for day, (beds, _) in series.items():
            cap, actual = series.get(day + lead * DAY, (0, 0))
            if beds <= 0 or cap <= 0:
                continue
            eligible += 1
            x = features(series, day, lead)
            if x is not None:
                rows.append(x + [actual])
                facilities.add(facility)
    if not rows:
        raise ValueError("No matching observations")
    data = np.asarray(rows, dtype=float)
    return data[:, :-1], data[:, -1], len(facilities), eligible


def train():
    training, test = dataset(2022), dataset(2025)
    result = dict(features=FEATURES, train_year=2022, evaluation_year=2025,
                  method="ridge, unscaled counts, unpenalized intercept", alpha=1.0,
                  models={})
    for unit in ("icu", "acute"):
        models = result["models"][unit] = {}
        for lead in range(1, 8):
            x, y, n, _ = examples(training, unit, lead)
            penalty = np.eye(x.shape[1]) * result["alpha"]
            penalty[0, 0] = 0
            weights = np.linalg.solve(x.T @ x + penalty, x.T @ y)
            z, actual, sites, eligible = examples(test, unit, lead)
            errors = np.maximum(0, z @ weights) - actual
            models[str(lead)] = dict(
                weights=weights.tolist(), train_rows=len(y), train_sites=n,
                test_rows=len(actual), test_sites=sites, eligible_pairs=eligible,
                mae=float(np.abs(errors).mean()), rmse=float(np.sqrt(np.mean(errors**2))),
                persistence_mae=float(np.abs(z[:, 1] - actual).mean()))
    return result
