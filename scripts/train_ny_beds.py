"""Fit 2022 NY HERDS models, then evaluate on 2025 observations."""
import hashlib
import json
from bestflow.artifacts import artifact_root
from bestflow.data.ny_herds import ROOT
from bestflow.models.ny_beds import train


if __name__ == "__main__":
    result = train()
    result["source_sha256"] = {
        file.name: hashlib.sha256(file.read_bytes()).hexdigest()
        for file in (ROOT / "beds_2022.csv.gz", ROOT / "beds_2025.csv.gz")
    }
    out = artifact_root() / "ny_herds/trained_model.json"
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(out)
