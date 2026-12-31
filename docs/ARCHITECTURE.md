# Architecture

## Shape

```
┌──────────────────────────────────────────────────────────────┐
│ Next.js 15 · React 19 · TypeScript · Tailwind                │
│  /                server-rendered landing page               │
│  /workspace       client app: assistant, calculator,          │
│                   documents, knowledge, projects              │
└───────────────┬──────────────────────────────────────────────┘
                │ HTTP/JSON, X-API-Key
┌───────────────▼──────────────────────────────────────────────┐
│ FastAPI · Python 3.10+                                       │
│  formulas.py   27 sourced formulas, solvers per variable      │
│  units.py      exact SI conversions + dimension checks        │
│  assistant.py  intent matching, quantity parsing, step trace   │
│  documents.py  PDF/text extraction, chunking, rule analysis    │
│  retrieval.py  BM25 index, query expansion, confidence         │
│  auth.py       hashed keys, roles, dependencies                │
└───────────────┬──────────────────────────────────────────────┘
                │ sqlite3
┌───────────────▼──────────────────────────────────────────────┐
│ SQLite                                                       │
│  projects · notes · documents · chunks · calculations         │
│  users · audit                                               │
└──────────────────────────────────────────────────────────────┘
```

## Why these choices

**Deterministic assistant.** A language model would make the demo more impressive and the answers less trustworthy. The engineering value is in the formula library and the unit algebra, so those are real and the natural-language layer is a matcher whose limits are visible in every response. When a model is added, it will be asked to select a formula and fill arguments — not to produce the number.

**BM25 in Python instead of a vector store.** The corpus is small and the ranking has to be explainable: each hit reports the document, page, chunk, score and matched terms. `BM25Index.search()` is the seam where Azure AI Search's hybrid ranking would be dropped in later.

**SQLite with a PostgreSQL-shaped schema.** Column names, keys and relationships map one-to-one onto a managed PostgreSQL instance. The migration is a connection-string change plus a data copy, not a redesign.

**One process, no queue.** Phase 1 does everything synchronously. Document ingestion for a 12 MB PDF is fast enough locally; a queue becomes necessary only when ingestion is asynchronous or multi-tenant.

## Data model

| Table | Purpose | Notes |
| --- | --- | --- |
| `projects` | Workspace containers | name, description, timestamps |
| `notes` | Free-text project memory | deletable per note by the user |
| `documents` | Uploaded files | sha256, page count, extracted text, analysis JSON |
| `chunks` | Retrieval units | page number, ordinal, 900-character windows with 140-character overlap |
| `calculations` | Calculation history | formula id, target, canonical inputs, result, unit |
| `users` | Local identities | salted key hash, role |
| `audit` | Mutation trail | actor, action, detail, timestamp |

## Request flow: one assistant question

1. `POST /api/assistant/query` with `{"query": "deflection ... F=12 kN, L=4 m"}`.
2. `match_formulas()` scores the question against every formula's name, tags and domain.
3. `parse_inputs()` reads `symbol = value unit` pairs, resolves them against that formula's variables and converts each to SI. A unit of the wrong dimension produces an explicit error, not a coerced number.
4. `Formula.solve()` evaluates the solver for the requested variable; missing inputs are returned as a list rather than guessed.
5. The response carries the answer, equation, substituted values, assumptions, reference and a confidence value derived from match strength and input completeness.
6. If a `project_id` was supplied, the calculation is written to `calculations` and the write is audited.

## Retrieval flow

1. `POST /api/kb/search` → corpus is assembled from `chunks` joined to `documents`, plus every note.
2. Tokens are lowercased, stop-worded, lightly stemmed and expanded through a small engineering synonym map; the expansions used are returned with each hit.
3. BM25 (`k1=1.5`, `b=0.75`) is blended with query coverage, so a chunk containing every concept outranks one repeating a single rare term.
4. `confidence()` combines top-hit coverage, normalised score and the gap to the second hit. It is labelled a ranking signal, not a probability.

## Local vs cloud

Every capability in this phase runs on one machine. The table in the README maps each Azure service in the brief to its local stand-in and its honest state. Infrastructure as code, tenant isolation, managed identity and Fabric analytics are phase-3 work with a named dependency, not a checkbox.

## Extension points

- `FORMULAS` — append a `Formula` with solvers, variables, assumptions and source; the API, calculator and assistant pick it up automatically.
- `BM25Index.search()` — replace with a hybrid semantic + vector retriever behind the same signature.
- `auth.require(role)` — swap the key lookup for an Entra ID token validator; every route already depends on the role.
- `documents.extract()` — add OCR or CAD parsers behind the same `(pages, engine)` contract.
