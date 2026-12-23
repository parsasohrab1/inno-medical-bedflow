"""Historical NY HERDS model reliability: strict target-date calibration/evaluation.

No patient-level data, no model refit and no operational forecasting claims.
"""
from collections import defaultdict
from datetime import timedelta
from math import ceil, sqrt

from bestflow.api.ny_beds import resources
from bestflow.models.ny_beds import features
from bestflow.models.ny_selected import estimate


def _metrics(records):
    """Mean absolute error, signed bias, and model-vs-persistence on one slice."""
    n = len(records)
    return {
        "pairs": n,
        "mae": round(sum(abs(item[2] - item[1]) for item in records) / n, 4),
        "rmse": round(sqrt(sum((item[2] - item[1]) ** 2 for item in records) / n), 4),
        "bias": round(sum(item[2] - item[1] for item in records) / n, 4),
        "persistence_mae": round(sum(abs(item[3] - item[1]) for item in records) / n, 4),
    }


def _pairs(models, groups, unit, lead):
    """All available matched target pairs; never infer or impute missing days."""
    spec = models[unit][str(lead)]
    output = []
    step = timedelta(days=lead)
    for (kind, facility), series in sorted(groups.items()):
        if kind != unit:
            continue
        for origin, (staffed, prior) in sorted(series.items()):
            target = origin + step
            future = series.get(target)
            if staffed <= 0 or future is None or future[0] <= 0:
                continue
            x = features(series, origin, lead)
            if x is None:
                continue
            prediction = estimate(spec, x)
            output.append((target, facility, float(future[1]), float(prediction), float(prior)))
    output.sort(key=lambda row: (row[0], row[1]))
    return output


def evaluate(document):
    if not isinstance(document, dict) or set(document) != {"unit", "lead_days", "coverage", "minimum_pairs"}:
        raise ValueError("Provide unit, lead_days, coverage and minimum_pairs")
    unit, lead = document["unit"], document["lead_days"]
    coverage, minimum = document["coverage"], document["minimum_pairs"]
    if unit not in ("icu", "acute") or type(lead) is not int or not 1 <= lead <= 7:
        raise ValueError("unit must be icu or acute and lead_days must be 1..7")
    if type(coverage) not in (int, float) or not 0.5 <= coverage <= 0.99:
        raise ValueError("coverage must be a finite number between 0.5 and 0.99")
    if type(minimum) is not int or not 2 <= minimum <= 1000:
        raise ValueError("minimum_pairs must be an integer from 2 to 1000")
    models, original_report, groups = resources()
    pairs = _pairs(models, groups, unit, lead)
    # A target-day split prevents same-day facility leakage across the two samples.
    days = sorted({row[0] for row in pairs})
    if len(days) < 20:
        raise ValueError("At least 20 unique observed target days are required")
    cutoff = days[max(0, int(len(days) * 0.6) - 1)]
    calibration = [r for r in pairs if r[0] <= cutoff]
    evaluation = [r for r in pairs if r[0] > cutoff]
    if len(calibration) < 10 or not evaluation:
        raise ValueError("Insufficient independent historical calibration/evaluation dates")
    residuals = sorted(abs(r[3] - r[2]) for r in calibration)
    rank = ceil((len(residuals) + 1) * coverage)
    # Conservative unbounded interval if the finite-sample quantile is unavailable.
    radius = residuals[rank - 1] if rank <= len(residuals) else None
    covered = 0
    width = 0.0
    sites = defaultdict(list)
    for target, facility, actual, predicted, baseline in evaluation:
        low = max(0.0, predicted - radius) if radius is not None else 0.0
        high = predicted + radius if radius is not None else None
        covered += int(actual >= low and (high is None or actual <= high))
        if high is not None:
            width += high - low
        sites[facility].append((target, actual, predicted, baseline))
    eligible, excluded = [], []
    for facility, records in sorted(sites.items()):
        if len(records) < minimum:
            excluded.append({"facility": facility, "pairs": len(records)})
            continue
        eligible.append({"facility": facility, **_metrics(records)})
    n_sites = len(eligible)
    total = sum(v["pairs"] for v in eligible)
    reference = original_report["results"][unit][str(lead)]
    return {
        "module": "ny_reliability_research",
        "source": "NY HERDS 2025 archive; stored selected model trained on 2022",
        "unit": unit, "lead_days": lead,
        "selected_model": models[unit][str(lead)]["name"],
        "nominal_coverage": coverage,
        "calibration": {"target_start": days[0].isoformat(), "target_end": cutoff.isoformat(),
                        "pairs": len(calibration), "unique_days": sum(d <= cutoff for d in days)},
        "evaluation": {"target_start": next(d for d in days if d > cutoff).isoformat(),
                       "target_end": days[-1].isoformat(), "pairs": len(evaluation),
                       "unique_days": sum(d > cutoff for d in days),
                       "metrics": _metrics([(day, actual, prediction, baseline)
                                            for day, facility, actual, prediction, baseline in evaluation]),
                       "empirical_interval_coverage": round(covered / len(evaluation), 4),
                       "interval_radius": round(radius, 4) if radius is not None else None,
                       "average_interval_width": round(width / len(evaluation), 4) if radius is not None else None},
        "facility_summary": {
            "minimum_pairs": minimum, "qualified_facilities": n_sites,
            "excluded_facilities": len(excluded), "excluded_pairs": sum(v["pairs"] for v in excluded),
            "macro_mae": round(sum(v["mae"] for v in eligible) / n_sites, 4) if n_sites else None,
            "micro_mae": round(sum(v["mae"] * v["pairs"] for v in eligible) / total, 4) if total else None,
            "model_wins": sum(v["mae"] < v["persistence_mae"] for v in eligible),
            "metrics": eligible, "excluded": excluded},
        "published_full_2025_test_mae": reference["test"]["mae"],
        "limitations": [
            "2025 was previously used for retrospective testing; this is a secondary analysis, not a new independent holdout.",
            "Calibration/evaluation split is chronological on target date; facility observations and errors are correlated, so nominal interval coverage is not guaranteed.",
            "Same selected 2022 model is frozen across both 2025 slices; no model refit or tuning occurs.",
            "Missing target/origin days and zero staffed capacity are excluded, never imputed; no patient-level data.",
            "Facility scorecards are descriptive and not fairness, statistical significance, operational safety or clinical validation."
        ]
    }
