# BestFlow Architecture

## 1. Architectural objective

Create a comprehensive, extensible hospital platform without coupling every workflow to one large application component. The initial architecture is an **API-first modular monolith** with clear domain boundaries, shared platform services, and explicit data contracts. This is simpler to test and deploy than premature microservices while retaining a path to service extraction.

## 2. Logical architecture

```mermaid
flowchart TB
  UX[Experience Layer\nExecutive / Department / Clinician / Workforce / Patient]
  API[API and Application Layer\nAuthentication / Routing / Workflow Orchestration]
  DOM[Hospital Domain Modules\nBeds / Patient Flow / Emergency / Workforce / OR\nPharmacy / Inventory / Equipment / Appointments\nFinance / Facilities / Quality and Safety]
  AI[Intelligence Layer\nForecasting / Risk / Optimization / Simulation\nExplainability / Anomaly Detection / AI Copilot]
  DATA[Data and Interoperability\nIngestion / Validation / Canonical Models / Events\nAnalytics Store / FHIR and HL7 Adapters]
  BASE[Platform Foundation\nIdentity / Authorization / Audit / Privacy\nMonitoring / Configuration / Backup]
  UX --> API --> DOM
  DOM <--> AI
  DOM <--> DATA
  AI <--> DATA
  API <--> BASE
  DOM <--> BASE
  DATA <--> BASE
```

## 3. Layers and responsibilities

### Experience layer

Role-appropriate interfaces: executive overview, departmental workspaces, clinician and nurse workspaces, workforce tools, and patient-facing services. Interfaces must only expose data and actions permitted to the authenticated role.

### Application and API layer

Owns request validation, authentication integration, authorization enforcement, API versioning, orchestration, idempotency, and consistent error handling. Domain rules remain in domain modules rather than being duplicated in controllers.

### Hospital domain modules

Each module owns its domain vocabulary, validation rules, application services, persistence interfaces, API routes, and tests. Initial module boundaries:

- Patient flow: admission, transfer, discharge, waiting lists, transport coordination.
- Bed and capacity: bed/room status, availability, assignment constraints, capacity provenance.
- Emergency: arrivals, triage workflow, queue and throughput analytics.
- Workforce: staff profiles, skill/role constraints, shift planning, workload analytics.
- Operating room: theatre schedules, utilization, turnover, recovery coordination.
- Pharmacy and inventory: stock, expiry, replenishment, procurement signals.
- Equipment: asset registry, availability, maintenance, downtime.
- Appointments and clinics: scheduling, cancellations, attendance, waiting time.
- Finance: billing, revenue and cost analytics, subject to financial-system integration.
- Facilities: energy, building services, maintenance requests.
- Quality and safety: incidents, audits, quality indicators, safety surveillance.
- Clinical support: carefully governed clinical workflow support; no autonomous diagnosis or prescribing in the initial scope.

### Intelligence layer

Reusable analytical capabilities consumed by domain modules:

- Forecasting: time-series and demand models with rolling-origin evaluation.
- Risk: configurable, validated rules and calibrated predictive risk estimates.
- Optimization: constraint-based recommendations with explainable objectives and constraints.
- Simulation: explicit what-if assumptions and scenario comparisons.
- Explainability: feature attribution, reason codes, model cards, and uncertainty communication.
- Anomaly detection: data-quality and operational pattern alerts.
- AI copilot: natural-language access to authorized, sourced, current information; read-only initially.

### Data and interoperability layer

Supports source adapters, validation, canonical domain models, event ingestion, analytics datasets, lineage, retention, and interoperability. HL7/FHIR adapters are integration boundaries, not assumptions that every hospital exposes identical data. Each integration requires mapping, conformance testing, and authorization.

### Platform foundation

Centralized identity, role/attribute-based authorization, audit trails, secrets management, encryption, configuration, observability, backup, recovery, and security controls.

## 4. Module contract

Every module should provide:

1. A documented purpose, owner, scope, and explicit exclusions.
2. Typed input/output schemas with versioning.
3. Domain services that do not depend on UI code.
4. API endpoints or CLI entry points where appropriate.
5. Unit and integration tests, including invalid and missing data cases.
6. Data provenance, freshness, and quality metadata.
7. Operational metrics, logs, and audit events where relevant.
8. Documentation of assumptions, limitations, and validation evidence.

Suggested common result envelope:

```json
{
  "module": "emergency_flow",
  "schema_version": "1.0",
  "generated_at": "<ISO-8601 timestamp>",
  "data_as_of": "<ISO-8601 timestamp>",
  "data_quality": "validated|partial|invalid",
  "result_type": "observed|predicted|scenario",
  "payload": {},
  "limitations": []
}
```

The timestamp placeholders are illustrative; production responses must use actual timestamps. The `result_type` distinction must be preserved through APIs, reports, and dashboards.

## 5. Suggested repository evolution

```text
src/bestflow/
  core/                 # schemas, configuration, errors, module contracts
  api/                  # API application and route registration
  modules/
    beds/
    patient_flow/
    emergency/
    workforce/
    operating_room/
    pharmacy/
    inventory/
    equipment/
    appointments/
    finance/
    facilities/
    quality_safety/
  intelligence/
    forecasting/
    risk/
    optimization/
    simulation/
    explainability/
    anomaly_detection/
    copilot/
  integrations/
    fhir/
    hl7/
    his/
  data/                 # ingestion and canonical data access

frontend/               # introduced when the API contracts stabilize
tests/
docs/
deployment/
```

This is a target structure, not a request to move existing files immediately. Preserve current import paths and tests during the first migration; introduce compatibility wrappers and move code incrementally.

## 6. Technology direction

A pragmatic starting stack is Python and FastAPI for backend APIs; PostgreSQL for transactional data; a separate analytical store only when justified; React and TypeScript for the web interface; Pandas/NumPy and scikit-learn/statsmodels for analytics; OR-Tools for constrained optimization; Docker for reproducible deployment; and standard observability tooling. Final selection depends on hospital IT constraints, hosting requirements, integration contracts, and security review.

## 7. Security, privacy, and safety by design

- Apply least-privilege access and separation of duties.
- Encrypt data in transit and at rest; manage secrets outside source control.
- Audit access, exports, changes, and automated recommendations.
- Minimize patient-identifiable data in analytics and development environments.
- Use de-identified or synthetic data for development unless authorized otherwise.
- Define retention, deletion, consent/legal basis, residency, and breach-response processes.
- Validate clinical and operational models locally before deployment; monitor drift and performance.
- Keep consequential clinical decisions and high-impact operational actions under authorized human control.
- Assess applicable local law and, where relevant, GDPR and medical-device/software requirements before deployment.

## 8. Architecture decision records to create

Before production implementation, record decisions for: identity provider; tenant and hospital isolation; transactional versus analytical storage; event transport; FHIR/HL7 scope; model registry and monitoring; deployment topology; data residency; and backup/recovery objectives.

## 9. Current-state boundary

The existing `inno-medical-bedflow` codebase remains the first capability area. The Utah source is de-identified room-occupancy data, not a complete operational ADT feed and not a source of ward-level or licensed bed capacity. No capacity-risk alert, clinical workflow, live integration, or whole-hospital claim should be presented as validated based on that dataset.
