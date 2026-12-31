# Feature status

Every capability carries one state. Nothing is listed as working unless it runs and is covered by a test.

| State | Meaning |
| --- | --- |
| **Implemented and tested** | Runs locally, covered by the automated suite, exercised in the running build |
| **Implemented, needs external integration** | Code exists and runs against a local stand-in; a real connection needs a credential or tenancy |
| **Planned** | Designed, not built |
| **Blocked** | Cannot proceed without the named dependency |

## Implemented and tested

| Capability | Evidence |
| --- | --- |
| Formula library (27 formulas, 6 domains) | `api/app/formulas.py`; `tests/test_formulas.py` |
| Inverse solving for any variable | `Formula.solve()`; `test_simply_supported_deflection_matches_hand_calc` |
| Unit conversion and dimension rejection | `api/app/units.py`; `test_unit_conversion_and_dimension_guard` |
| Assistant intent matching and step trace | `api/app/assistant.py`; `tests/test_assistant.py` |
| Refusal when no formula is grounded | `test_refuses_to_answer_without_a_grounded_formula` |
| Missing-input reporting | `test_reports_missing_inputs_instead_of_guessing` |
| PDF and text extraction | `api/app/documents.py`; `test_extract_plain_text`, live upload of `docs/demo/pump-station-spec.pdf` (2 pages, 4 chunks) |
| Document analysis (headings, standards, quantities, flags) | `test_analysis_counts_and_detections`; live run detected ISO 9906, ASME B31.3, ASTM A615, ACI 318, IEC 60034 and 4 TBD flags |
| Chunking with page numbers | `test_chunking_keeps_page_numbers` |
| BM25 retrieval with citations | `api/app/retrieval.py`; `tests/test_retrieval.py` |
| Retrieval confidence | `confidence()`; `test_confidence_is_bounded_and_ordered` |
| Project memory round-trip and deletion | `test_project_memory_round_trip` |
| Role-based access control | `test_auth_is_enforced`, `test_viewer_cannot_write` |
| Rate limiting | `test_rate_limit_returns_429` |
| Audit trail | `test_audit_trail_records_writes` |
| Responsive UI, focus states, reduced motion | Visual check at 1440px and 390px; `app/globals.css` |
| CI pipeline | `.github/workflows/ci.yml` |

## Implemented, needs external integration

| Capability | What exists | What is missing |
| --- | --- | --- |
| None in phase 1 | — | — |

Phase 1 deliberately keeps every feature inside local execution, so this bucket is empty rather than padded.

## Planned

| Capability | Notes |
| --- | --- |
| Multimodal assistant | Needs a hosted multimodal model; the formula layer already returns the grounding a model would use |
| Azure AI Search hybrid ranking | `BM25Index.search()` is the seam |
| Report export (PDF/DOCX) | Deterministic templates over existing calculation and analysis data |
| Interactive engineering canvas | Frontend module |
| MCP server and AK MCP Hub | Tool registry, schema validation, approval gate |
| Browser, Edge and VS Code extensions | Requires a stable public API |
| Postgres migration | Schema is already PostgreSQL-shaped |

## Blocked

| Capability | Exact dependency |
| --- | --- |
| Microsoft Entra ID sign-in | An Azure tenant with an app registration (owner: Amer, needs account) |
| Azure AI Search / Foundry / OpenAI calls | Azure subscription with billing enabled; explicit approval required before provisioning |
| Fabric and Power BI dashboards | Fabric capacity or a Power BI Pro licence |
| Multi-tenant collaboration | Identity provider plus a shared database and a data-residency decision |
| GitHub-hosted CI runs | A pushed repository (workflow file is ready) |
