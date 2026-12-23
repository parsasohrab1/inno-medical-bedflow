"""Facility-aware retrospective model quality; protects against misleading pooled error."""
from collections import defaultdict
from datetime import date
from math import isfinite, sqrt
from bestflow.core.contracts import ModuleResult, ModuleStatus

def report(document):
    if not isinstance(document, dict) or set(document) != {"observations", "minimum_pairs"}:
        raise ValueError("Provide observations and minimum_pairs")
    rows = document["observations"]
    minimum = document["minimum_pairs"]
    if type(minimum) is not int or not 2 <= minimum <= 1000:
        raise ValueError("minimum_pairs must be an integer from 2 to 1000")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("observations must contain 1..10000 rows")
    by_site = defaultdict(list)
    unique = set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {"facility", "date", "actual", "predicted", "baseline"}:
            raise ValueError(f"observations[{i}] invalid shape")
        facility = row["facility"]
        if not isinstance(facility, str) or not 1 <= len(facility) <= 64:
            raise ValueError("Facility must be a non-empty pseudonymous ID of at most 64 chars")
        try:
            day = date.fromisoformat(row["date"])
        except (ValueError, TypeError):
            raise ValueError(f"observations[{i}].date must be ISO YYYY-MM-DD") from None
        if (facility, day) in unique:
            raise ValueError("Duplicate facility/date pairs are not supported")
        unique.add((facility, day))
        values = [row[k] for k in ("actual", "predicted", "baseline")]
        if any(type(x) not in (int, float) or not isfinite(x) or not 0 <= x <= 1000000 for x in values):
            raise ValueError("actual, predicted and baseline must be finite nonnegative counts")
        by_site[facility].append(tuple(float(x) for x in values))
    qualified = []
    omitted = []
    for facility, values in sorted(by_site.items()):
        if len(values) < minimum:
            omitted.append({"facility": facility, "rows": len(values)})
            continue
        n = len(values)
        errors = [p - a for a, p, b in values]
        baseline = [abs(b - a) for a, p, b in values]
        qualified.append({"facility": facility, "rows": n,
            "mae": round(sum(abs(e) for e in errors) / n, 4),
            "rmse": round(sqrt(sum(e * e for e in errors) / n), 4),
            "baseline_mae": round(sum(baseline) / n, 4),
            "bias": round(sum(errors) / n, 4)})
    if not qualified:
        return ModuleResult.create(module="facility_scorecard", result_type="observed",
            data_quality=ModuleStatus.PARTIAL, payload={
                "qualified_facilities": 0, "omitted_facilities": omitted, "facility_metrics": [],
                "macro_mae": None, "micro_mae": None, "macro_baseline_mae": None},
            limitations=("No facilities passed minimum_pairs; no inference possible.",
                         "Facility IDs must not identify individual patients.")).to_dict()
    total = sum(v["rows"] for v in qualified)
    macro = sum(v["mae"] for v in qualified) / len(qualified)
    micro = sum(v["mae"] * v["rows"] for v in qualified) / total
    macro_base = sum(v["baseline_mae"] for v in qualified) / len(qualified)
    return ModuleResult.create(module="facility_scorecard", result_type="observed",
        data_quality=ModuleStatus.PARTIAL if omitted else ModuleStatus.OK,
        payload={"qualified_facilities": len(qualified), "qualified_pairs": total,
                 "omitted_facilities": omitted, "facility_metrics": qualified,
                 "macro_mae": round(macro, 4), "micro_mae": round(micro, 4),
                 "macro_baseline_mae": round(macro_base, 4),
                 "facility_model_wins": sum(v["mae"] < v["baseline_mae"] for v in qualified)},
        limitations=("Facility macro scores weight each facility equally; micro scores weight pairs.",
                     "Small or excluded facilities can bias comparison; no significance test is performed.",
                     "Historical aggregate forecasts only, not a clinical performance or fairness assessment.")).to_dict()
