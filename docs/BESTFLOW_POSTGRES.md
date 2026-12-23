# BestFlow PostgreSQL persistence foundation

## Scope

Migration 001 creates an append-only table for aggregate ModuleResult envelopes, a schema migration ledger, and indexes for module/time and result-type/time queries. The repository adapter is bestflow.data.PostgresResultStore. It stores aggregate JSON payloads and provenance metadata; it does not persist emergency visit rows, names, medical record numbers, clinical notes, or other patient-level data.

The database layer is optional. Install the driver with pip install -e ".[postgres]" and set BESTFLOW_DATABASE_URL in the process environment. Never commit credentials or place DSNs in source files. Apply the SQL migration using a dedicated migration identity. The runtime database identity should have only the minimum required SELECT/INSERT privileges; it should not own the schema or be able to alter tables or delete audit-relevant results.

## Apply migration

For a controlled development PostgreSQL instance:

```powershell
psql "$env:BESTFLOW_DATABASE_URL" -v ON_ERROR_STOP=1 -f migrations/001_create_module_results.sql
```

The migration is idempotent for repeated development application. Production rollout still requires a reviewed migration process, backups, access controls, retention policy, and restore testing.

## Use the repository

```python
from bestflow.data import PostgresResultStore

store = PostgresResultStore.from_environment()
run_id = store.save(module_result)
record = store.get(run_id)
```

The connection factory can also be injected for tests or managed connection pools. Writes use parameterized SQL and commit/rollback behavior supplied by the psycopg connection context manager. save accepts only the shared ModuleResult contract and rejects timezone-naive timestamps.

## Important limitations

- This commit adds a persistence adapter and schema, not a live database connection or deployment.
- No PostgreSQL server was provisioned and no migration was applied to a live database in this development environment.
- The API does not automatically persist results yet; persistence should be wired only after deployment configuration, access control, and failure semantics are agreed.
- predicted and scenario are supported by the schema but are not evidence that those capabilities have been clinically or operationally validated.
- This table stores derived aggregate outputs. A production audit design must separately define access logs, retention, integrity protection, and legal requirements.

## Tests

```powershell
$env:PYTHONPATH = "src"
python -m unittest tests.test_bestflow_postgres -v
```

Tests use a fake connection and do not require a running PostgreSQL server.
