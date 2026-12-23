-- BestFlow migration 001: append-only aggregate module result storage.
CREATE TABLE IF NOT EXISTS bestflow_schema_migrations (
    version integer PRIMARY KEY,
    applied_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS bestflow_module_results (
    run_id uuid PRIMARY KEY,
    module text NOT NULL CHECK (length(module) BETWEEN 1 AND 120),
    schema_version text NOT NULL CHECK (length(schema_version) BETWEEN 1 AND 32),
    generated_at timestamptz NOT NULL,
    data_as_of timestamptz,
    data_quality text NOT NULL CHECK (data_quality IN ('ok', 'partial', 'invalid')),
    result_type text NOT NULL CHECK (result_type IN ('observed', 'predicted', 'scenario')),
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    limitations jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(limitations) = 'array'),
    stored_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_bestflow_results_module_generated
    ON bestflow_module_results (module, generated_at DESC);
CREATE INDEX IF NOT EXISTS idx_bestflow_results_type_generated
    ON bestflow_module_results (result_type, generated_at DESC);

INSERT INTO bestflow_schema_migrations (version)
VALUES (1) ON CONFLICT (version) DO NOTHING;
