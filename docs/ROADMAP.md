# Roadmap

Phase 1 is this repository. Later phases add scope only when each item can be tested.

## Phase 1 — Engineering Intelligence core (delivered)

Verified formulas, unit algebra, assistant with step traces, document analysis, cited retrieval, project memory, local RBAC, audit, CI, screenshots, documentation.

## Phase 2 — AMER Smart Infrastructure

A second application in the same identity and quality bar:

- Simulated IoT feed with a documented synthetic dataset (clearly labelled as synthetic).
- Energy, water and asset-health scoring with the formulas shown.
- Anomaly detection with a real statistical baseline (rolling z-score and IQR), evaluated against injected faults.
- Predictive maintenance from a small, reproducible time-series model, with accuracy reported from actual test runs.
- Geospatial view and scenario simulation.
- Every metric traceable to the code that produced it; no decorative dashboard.

**Dependency:** none for the local build. Fabric and Power BI remain architecture until a licence exists.

## Phase 3 — The connected workflow

The demonstration that has to work end to end:

1. A simulated sensor event raises an anomaly in the infrastructure product.
2. The infrastructure product asks the engineering product for the relevant technical basis.
3. The assistant retrieves cited documents and selects the governing formula.
4. The algorithm layer compares candidate explanations and ranks them.
5. A **human approval gate** blocks any recommendation from leaving the system until a named user approves it.
6. An **exportable report** (PDF/Markdown) is produced with the evidence chain: event, retrieved sources, formula, calculation, decision, approver.

**Dependency:** phase 2 plus report templating. No paid service.

## Phase 4 — Microsoft ecosystem

Entra ID, Azure AI Search, Container Apps, Application Insights, Key Vault, Bicep infrastructure. Each lands only when an Azure subscription with an approved budget exists, and each replaces a named local stand-in rather than sitting beside it.

## Explicitly out of scope

- Fabricating benchmarks, users, awards or certifications.
- Presenting a simulated connector as a live integration.
- Provisioning paid resources without Amer's explicit approval.
