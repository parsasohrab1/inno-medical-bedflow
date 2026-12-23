"""Locate trusted, locally generated research files."""
import os
from pathlib import Path


def artifact_root() -> Path:
    configured = os.environ.get("BESTFLOW_ARTIFACT_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(__file__).resolve().parents[2] / "data" / "processed"
