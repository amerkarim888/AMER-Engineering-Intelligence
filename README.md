# AMER Engineering Intelligence

A local-first engineering workspace: verified calculations, document analysis, cited retrieval and persistent project memory. Built by [Amer Karim](https://eng-amer-karim.pages.dev).

Most "AI engineering" demos answer with prose you cannot check. This one refuses to. Every number it produces comes from a sourced closed-form formula, with the units converted to SI, the substituted values shown, the assumptions listed, and the reference named. When a question cannot be grounded in that library, the assistant says so.

![Landing page](docs/screenshots/home-desktop.png)

## What actually runs today

| Module | What it does | Status |
| --- | --- | --- |
| Verified formula engine | 27 formulas across structural, fluid, thermal, electrical, mechanical and civil engineering, each solvable forward and inverse | **Implemented and tested** |
| Engineering assistant | Matches a question to a formula, parses quantities with units, converts to SI, solves, and returns the worked steps | **Implemented and tested** |
| Unit algebra | Exact SI conversion table with dimension checking; a wrong dimension is rejected, never silently accepted | **Implemented and tested** |
| Document analysis | PDF (pypdf, with a `pdftotext` fallback) and text extraction; headings, standards references, quantities, equations and open-item flags | **Implemented and tested** |
| Knowledge base | BM25 retrieval over uploaded documents and project notes, with document/page/chunk citations and a confidence signal | **Implemented and tested** |
| Project memory | Projects, notes, calculation history and documents in SQLite, with per-note deletion and an audit trail | **Implemented and tested** |
| Local security | Hashed API keys, three roles, per-key rate limiting, audit log | **Implemented and tested** |
| CI | GitHub Actions: pytest on Python 3.10 and 3.12, frontend typecheck and production build | **Implemented** |

### Not implemented in this phase

These are architecture and intent, not working integrations. Nothing in the UI pretends otherwise.

| Capability | State | Dependency |
| --- | --- | --- |
| Multimodal assistant (drawings, photos, CAD geometry) | Planned | A hosted multimodal model provider and budget approval |
| Neural embeddings / Azure AI Search hybrid ranking | Planned | Azure subscription and an embedding deployment |
| MCP server and AK MCP Hub tool registry | Planned | Design decision on the hub's transport and auth model |
| Interactive engineering canvas, report export | Planned | — |
| Browser, Edge and VS Code extensions | Planned | A published API surface |
| Microsoft Entra ID, Fabric, Foundry, Power BI | Planned | Microsoft 365 / Azure tenancy and paid capacity |
| Multi-user collaboration and tenancy | Blocked | Identity provider plus a shared database |

The full status matrix, including what each blocked item is waiting on, is in [docs/STATUS.md](docs/STATUS.md).

## Screenshots

| Workspace — assistant | Workspace — calculator |
| --- | --- |
| ![Assistant](docs/screenshots/workspace-assistant.png) | ![Calculator](docs/screenshots/workspace-calculator.png) |

| Workspace — knowledge base | Workspace — documents |
| --- | --- |
| ![Knowledge](docs/screenshots/workspace-knowledge.png) | ![Documents](docs/screenshots/workspace-documents.png) |

All screenshots were captured from the running build, not mocked up. `scripts/screenshot.mjs` drives Chrome over the DevTools Protocol and reproduces them.

## Quick start

Two processes, no accounts, no cloud services.

```bash
# 1. API  (Python 3.10+)
cd api
python3 -m pip install -r requirements-dev.txt
python3 -m uvicorn app.main:app --reload --port 8000

# 2. Web  (Node 20+)
cd web
npm install
npm run dev            # http://localhost:3000
```

Open <http://localhost:3000>, then **Open workspace**. The local admin key seeded on first run is `amer-dev-admin-key`; change it with `AMER_DEMO_ADMIN_KEY` before anything else (see `.env.example`).

Try this in the assistant:

```
Deflection of a simply supported beam, F=12 kN, L=4 m, E=200 GPa, I=8.53e-6 m4
```

You get 9.379 mm, the substitution in SI, the Euler-Bernoulli assumptions and the reference. Change `F` to `120 kN` and the answer changes accordingly: the arithmetic is real.

A demo PDF lives in `docs/demo/`; upload it from the Documents tab and search for "design flow" in the Knowledge tab to see citations and confidence.

## Tests

```bash
cd api && python3 -m pytest        # 38 tests
cd web && npm run typecheck        # strict TypeScript
cd web && npm run build            # production build
```

```
38 passed
```

The suite covers formula values against hand calculations, inverse solving, unit algebra and dimension rejection, retrieval ranking and citation fields, document chunking and detection, API authentication and role enforcement, project memory round-trips, audit writes and rate limiting.

## Architecture

```
Next.js 15 (App Router, React 19, TypeScript, Tailwind)
        │  fetch, X-API-Key
        ▼
FastAPI (Python 3.10+)  ── formula engine · document analysis · BM25 index · RBAC · audit
        │  sqlite3
        ▼
SQLite (projects, notes, documents, chunks, calculations, users, audit)
```

No model API is called at runtime. The assistant is a deterministic matcher over the formula library, which is why its answers are reproducible and its failures are explicit. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) has the schema, the request flow and the honest mapping to Azure services.

## Microsoft technology mapping

The brief asks for an Azure-native platform. This phase implements the local equivalent of each layer and states plainly what is not built yet:

| Specified | In this repository | State |
| --- | --- | --- |
| Azure AI Search (hybrid semantic + vector) | Local BM25 index with query expansion and citations | Planned |
| Azure Functions / Container Apps | FastAPI on uvicorn, single process | Planned |
| Microsoft Entra ID + managed identity | Hashed API keys with viewer/engineer/admin roles | Planned |
| Azure Database for PostgreSQL | SQLite with a PostgreSQL-shaped schema | Planned |
| Application Insights | Local audit table and structured logs | Planned |
| Microsoft Foundry / Azure OpenAI | No model calls at runtime | Not started |
| Microsoft Fabric / Power BI | Not implemented, no dashboards claimed | Not started |

## Security

Local API keys are stored as salted SHA-256 hashes; roles gate every write; requests are rate limited per key; mutations are audited; uploads are capped at 12 MB; the CORS origin list is explicit. Prompt-injection defences are **not** implemented because no language model receives document text in this phase — that changes the day a model is added, and [docs/SECURITY.md](docs/SECURITY.md) says so instead of claiming a protection that does not exist.

## Roadmap

Phase 1 (this repository) is the calculation and retrieval core. Phase 2 adds the infrastructure product, and phase 3 connects them through a single workflow with a human approval gate and an exportable report. [docs/ROADMAP.md](docs/ROADMAP.md) lists each item with its status and dependency.

## License

MIT — see [LICENSE](LICENSE).

## Contact

Amer Karim · [amerkarimahmed114@gmail.com](mailto:amerkarimahmed114@gmail.com) · [GitHub](https://github.com/amerkarim888) · [Portfolio](https://eng-amer-karim.pages.dev)

This is an independent engineering project. It is not affiliated with, endorsed by, or certified by Microsoft, and completing it does not grant any Microsoft credential or program eligibility.
