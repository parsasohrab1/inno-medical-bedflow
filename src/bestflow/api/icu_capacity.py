"""Read-only API adapter for the trained RKI/DIVI ICU capacity research artifact."""
import json
from bestflow.artifacts import artifact_root


def icu_capacity_metrics():
    artifact_path = artifact_root() / "rki_icu" / "trained_model.json"
    try:
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if artifact.get("artifact_type") != "bestflow_rki_icu_capacity_baseline":
        return None
    return {
        "module": "icu_capacity_intelligence",
        "result_type": "predicted",
        "source": artifact.get("source"),
        "training": artifact.get("training"),
        "latest_observed": artifact.get("latest_observed"),
        "models": artifact.get("models"),
        "validation_summary": artifact.get("validation_summary"),
        "limitations": artifact.get("limitations", []),
    }
