"""PostgreSQL persistence for versioned module results."""
import json
import os
from datetime import datetime
from typing import Any, Callable
from uuid import uuid4

from bestflow.core.contracts import ModuleResult


class PostgresResultStore:
    """Append-only store for aggregate module outputs (not visit-level events)."""
    def __init__(self, connection_factory: Callable[[], Any]):
        if not callable(connection_factory):
            raise TypeError("connection_factory must be callable")
        self._connection_factory = connection_factory

    @classmethod
    def from_environment(cls):
        dsn = os.environ.get("BESTFLOW_DATABASE_URL")
        if not dsn:
            raise RuntimeError("BESTFLOW_DATABASE_URL is not configured")
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError("Install the optional dependency with: pip install .[postgres]") from exc
        return cls(lambda: psycopg.connect(dsn))

    def save(self, result: ModuleResult) -> str:
        if not isinstance(result, ModuleResult):
            raise TypeError("result must be a ModuleResult")
        run_id = str(uuid4())
        data = result.to_dict()
        with self._connection_factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO bestflow_module_results
                    (run_id, module, schema_version, generated_at, data_as_of,
                     data_quality, result_type, payload, limitations)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)""",
                    (run_id, data["module"], data["schema_version"],
                     _aware_timestamp(data["generated_at"], "generated_at"),
                     _aware_timestamp(data["data_as_of"], "data_as_of") if data["data_as_of"] else None,
                     data["data_quality"], data["result_type"],
                     json.dumps(data["payload"], allow_nan=False),
                     json.dumps(data["limitations"], allow_nan=False)),
                )
        return run_id

    def get(self, run_id: str) -> dict[str, Any] | None:
        with self._connection_factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """SELECT run_id, module, schema_version, generated_at, data_as_of,
                    data_quality, result_type, payload, limitations
                    FROM bestflow_module_results WHERE run_id = %s""",
                    (str(run_id),),
                )
                row = cursor.fetchone()
        if row is None:
            return None
        keys = ("run_id", "module", "schema_version", "generated_at", "data_as_of",
                "data_quality", "result_type", "payload", "limitations")
        record = dict(zip(keys, row))
        record["run_id"] = str(record["run_id"])
        record["generated_at"] = record["generated_at"].isoformat()
        record["data_as_of"] = record["data_as_of"].isoformat() if record["data_as_of"] else None
        return record


def _aware_timestamp(value: str, field: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO-8601 timestamp string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a UTC offset")
    return parsed
