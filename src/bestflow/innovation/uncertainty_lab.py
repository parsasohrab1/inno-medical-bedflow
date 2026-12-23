"""Time-ordered split-conformal absolute-error diagnostics, research use only."""
from datetime import date
from math import ceil, isfinite
from bestflow.core.contracts import ModuleResult, ModuleStatus

def _date(value):
    if not isinstance(value, str):
        raise ValueError("date must be a YYYY-MM-DD string")
    try:
        result = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("date must be a valid YYYY-MM-DD string") from exc
    if result.isoformat() != value:
        raise ValueError("date must use YYYY-MM-DD")
    return result

def _number(value, name):
    if type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 1000000:
        raise ValueError(f"{name} must be a finite nonnegative number <= 1000000")
    return float(value)

def _rows(values, name):
    if not isinstance(values, list) or not 1 <= len(values) <= 5000:
        raise ValueError(f"{name} must be 1..5000 matched prediction rows")
    parsed = []
    for i, row in enumerate(values):
        if not isinstance(row, dict) or set(row) != {"date", "actual", "predicted"}:
            raise ValueError(f"{name}[{i}] must have date, actual, predicted")
        parsed.append((_date(row["date"]), _number(row["actual"], "actual"),
                       _number(row["predicted"], "predicted")))
    if len({r[0] for r in parsed}) != len(parsed):
        raise ValueError(f"{name} has duplicate dates")
    return sorted(parsed)

def evaluate(document):
    if not isinstance(document, dict) or set(document) != {"coverage", "calibration", "evaluation"}:
        raise ValueError("Expected coverage, calibration and evaluation")
    target = document["coverage"]
    if type(target) not in (int, float) or not isfinite(target) or not 0.5 <= target <= 0.99:
        raise ValueError("coverage must be a finite number from 0.5 to 0.99")
    calibration = _rows(document["calibration"], "calibration")
    evaluation = _rows(document["evaluation"], "evaluation")
    if len(calibration) < 10:
        raise ValueError("At least 10 calibration examples are required")
    if calibration[-1][0] >= evaluation[0][0]:
        raise ValueError("Evaluation dates must strictly follow calibration dates")
    # Standard finite-sample split-conformal absolute residual quantile, conservative
    # order statistic and +infinity fallback when calibration sample is insufficient.
    n = len(calibration)
    rank = ceil((n + 1) * target)
    residuals = sorted(abs(actual - predicted) for _, actual, predicted in calibration)
    if rank > n:
        radius = None  # infinite-radius interval; no spurious finite coverage
    else:
        radius = residuals[rank - 1]
    result = []
    hits = 0
    total_width = 0.0
    for day, actual, prediction in evaluation:
        lower = max(0.0, prediction - radius) if radius is not None else 0.0
        upper = prediction + radius if radius is not None else None
        hit = actual >= lower and (upper is None or actual <= upper)
        hits += int(hit)
        if upper is not None:
            total_width += upper - lower
        result.append({"date": day.isoformat(), "actual": actual, "predicted": prediction,
                       "lower": round(lower, 4), "upper": round(upper, 4) if upper is not None else None,
                       "covered": hit})
    count = len(result)
    return ModuleResult.create(
        module="uncertainty_lab", result_type="observed",
        data_as_of=evaluation[-1][0].isoformat(),
        data_quality=ModuleStatus.PARTIAL if radius is None else ModuleStatus.OK,
        payload={"target_coverage": target, "calibration_count": n, "evaluation_count": count,
                 "radius": radius, "infinite_radius": radius is None,
                 "empirical_coverage": round(hits / count, 4),
                 "average_interval_width": round(total_width / count, 4) if radius is not None else None,
                 "intervals": result},
        limitations=("The exchangeability assumption can fail for time-dependent or changing hospital data.",
                     "Coverage is evaluated out-of-time, not a prospective or clinical guarantee.",
                     "Use one forecast horizon and one target definition per call; no automatic operational decisions.")
    ).to_dict()
