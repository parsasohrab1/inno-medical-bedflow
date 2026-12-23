"""Versioned, provenance-aware contracts shared by BestFlow modules."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping

class ModuleStatus(str, Enum):
    OK = "ok"
    PARTIAL = "partial"
    INVALID = "invalid"

@dataclass(frozen=True)
class ModuleResult:
    module: str
    schema_version: str
    generated_at: str
    data_as_of: str | None
    data_quality: ModuleStatus
    result_type: str
    payload: Mapping[str, Any]
    limitations: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def create(cls, *, module: str, payload: Mapping[str, Any], result_type: str = "observed",
               data_as_of: str | None = None, data_quality: ModuleStatus = ModuleStatus.OK,
               limitations: tuple[str, ...] = (), schema_version: str = "1.0"):
        if result_type not in {"observed", "predicted", "scenario"}:
            raise ValueError("result_type must be observed, predicted, or scenario")
        return cls(module, schema_version, datetime.now(timezone.utc).isoformat(), data_as_of,
                   data_quality, result_type, dict(payload), tuple(limitations))

    def to_dict(self) -> dict[str, Any]:
        return {"module": self.module, "schema_version": self.schema_version,
                "generated_at": self.generated_at, "data_as_of": self.data_as_of,
                "data_quality": self.data_quality.value, "result_type": self.result_type,
                "payload": dict(self.payload), "limitations": list(self.limitations)}
