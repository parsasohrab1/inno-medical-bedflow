# BestFlow Module Catalogue

This catalogue defines the intended product scope. A listed module is a planned capability, not evidence that it has already been implemented or validated.

| Domain | Module | Initial responsibilities | Key data dependencies |
|---|---|---|---|
| Patient flow | Bed and capacity | Bed/room status, availability, assignment constraints | Authoritative bed/ward inventory and status events |
| Patient flow | Patient flow | Admission, transfer, discharge, throughput | Authorized patient movement events |
| Patient flow | Emergency | Arrival, triage workflow, queue and throughput analytics | ED arrival and workflow timestamps |
| Patient flow | Admission and discharge | Workflow coordination and discharge readiness tracking | HIS/EHR workflow events and local policy |
| Patient flow | Patient transport | Internal transfer requests and coordination | Transport requests, locations, resources |
| Workforce | Staff management | Workforce registry and role/skill availability | HR and workforce systems |
| Workforce | Shift planning | Constraint-aware scheduling and coverage analysis | Contracts, skills, availability, labor rules |
| Perioperative | Operating room | Schedule, utilization, turnover and recovery coordination | Theatre schedule and procedure events |
| Medication | Pharmacy | Medication inventory workflow and replenishment signals | Pharmacy inventory and dispensing systems |
| Supply chain | Inventory and procurement | Stock, expiry, reorder and supplier analytics | ERP, inventory and purchasing records |
| Assets | Equipment management | Asset availability, maintenance and downtime | Asset registry and maintenance records |
| Access | Appointments and clinics | Scheduling, cancellations, attendance and wait times | Scheduling and outpatient systems |
| Diagnostics | Laboratory workflow | Order-to-result process analytics | LIS integration and timestamps |
| Diagnostics | Imaging workflow | Scheduling and process analytics | RIS/PACS integration metadata |
| Finance | Billing and revenue | Billing workflow and financial analytics | Finance and billing systems |
| Facilities | Energy and facilities | Energy, maintenance and building operations | Building-management and meter systems |
| Governance | Quality and safety | Incidents, audits and quality indicators | Authorized quality and safety records |
| Clinical support | Clinical decision support | Governed workflow support and evidence display | Validated clinical data, protocols and approvals |

## Shared intelligence capabilities

| Capability | Reuse across | Required safeguards |
|---|---|---|
| Forecasting | ED demand, appointments, inventory, staffing, occupancy | Temporal validation, uncertainty, drift monitoring |
| Risk engine | Capacity, stockout, delay, equipment downtime | Local calibration, transparent thresholds, false-alert review |
| Optimization | Staff schedules, theatre schedules, resource allocation | Explicit constraints, fairness, feasibility and human approval |
| What-if simulation | Capacity, staffing, demand and resource scenarios | Label assumptions and simulated outputs clearly |
| Explainability | Forecasts, risks and recommendations | Faithful explanations and limitations |
| Anomaly detection | Data quality and operational monitoring | Alert triage and feedback to reduce noise |
| AI copilot | Authorized cross-module analytics | Source citations, permission checks, read-only first release |

## Recommended implementation sequence

1. Platform foundation and common module contracts.
2. Bed/room occupancy and patient-flow foundation, preserving the existing research code.
3. Emergency-flow analytics.
4. Workforce planning.
5. Operating-room and equipment workflows.
6. Pharmacy and inventory.
7. Appointments and outpatient services.
8. Finance, facilities, quality and safety.
9. Governed AI copilot and cross-module intelligence.
10. Deeper clinical workflow support only after clinical governance and validation.

## Definition of done for a module

- Scope, users, workflows, exclusions, and data sources documented.
- Input/output schemas and API contract versioned.
- Authorization and audit requirements implemented.
- Unit, integration, and data-quality tests pass.
- Synthetic/de-identified fixtures and reproducible examples provided.
- Operational and model metrics defined where applicable.
- User-facing outputs distinguish observed, predicted, and scenario data.
- Limitations, failure modes, and validation status documented.
- No production or clinical claims without evidence from the intended environment.


## Implemented prototype modules (December 2026)

- `emergency_flow`: emergency arrival, assessment-wait and completed length-of-stay summaries. API: `POST /api/v1/emergency/summary`.
- `patient_flow`: descriptive admission, transfer and discharge event summaries. API: `POST /api/v1/patient-flow/summary`.
- `workforce_coverage`: role-level shift coverage from aggregate required/assigned headcounts. API: `POST /api/v1/workforce/coverage`.
- `icu_capacity_intelligence`: read-only RKI/DIVI Germany-wide adult ICU capacity research metrics and historical 7-day baseline forecasts. API: `GET /api/v1/icu-capacity/research-metrics`. Source snapshot ends 2023-04-04; not live hospital capacity. See `docs/RKI_ICU_CAPACITY_EXPERIMENT.md`.

These are prototype analytics modules using supplied event/aggregate inputs. They do not connect to hospital source systems, infer live bed census, validate safe staffing, or make clinical decisions. See `docs/BESTFLOW_PATIENT_FLOW.md` and `docs/BESTFLOW_WORKFORCE.md`.
