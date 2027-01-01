# API reference

Base URL `http://localhost:8000`. Interactive docs at `/docs` (OpenAPI).

Authentication: `X-API-Key` header. Roles: `viewer` (read), `engineer` (write), `admin` (users, audit).

| Method | Path | Role | Purpose |
| --- | --- | --- | --- |
| GET | `/api/health` | none | Liveness |
| GET | `/api/stats` | viewer | Counts across the workspace |
| GET | `/api/formulas` | none | Formula catalogue (`?domain=`, `?q=`) |
| GET | `/api/formulas/{id}` | none | One formula with variables and source |
| GET | `/api/units` | none | Supported units and their dimensions |
| POST | `/api/convert` | none | Convert a value between units of the same dimension |
| POST | `/api/assistant/query` | viewer | Grounded answer with steps and confidence |
| POST | `/api/calculator/solve` | viewer | Solve a named formula for a target variable |
| POST | `/api/documents` | engineer | Upload and analyse a document |
| GET | `/api/documents` | viewer | List documents with analysis |
| DELETE | `/api/documents/{id}` | engineer | Delete a document and its chunks |
| POST | `/api/kb/search` | viewer | BM25 search with citations |
| GET | `/api/projects` | viewer | List projects with counts |
| POST | `/api/projects` | engineer | Create a project |
| GET | `/api/projects/{id}/memory` | viewer | Notes, calculations, documents |
| POST | `/api/projects/{id}/notes` | engineer | Add a note |
| DELETE | `/api/projects/{id}/notes/{note_id}` | engineer | Delete a note (user-controlled deletion) |
| GET | `/api/users` | admin | List local users |
| POST | `/api/users` | admin | Create a user; returns the raw key once |
| GET | `/api/audit` | admin | Recent audit entries |

## Examples

```bash
curl -s http://localhost:8000/api/health

curl -s -X POST http://localhost:8000/api/assistant/query \
  -H "X-API-Key: amer-dev-admin-key" -H "Content-Type: application/json" \
  -d '{"query":"bending stress M=30 kNm, c=100 mm, I=8.53e-6 m4"}'

curl -s -X POST http://localhost:8000/api/calculator/solve \
  -H "X-API-Key: amer-dev-admin-key" -H "Content-Type: application/json" \
  -d '{"formula_id":"beam-deflection-point","target":"delta",
       "inputs":{"F":12,"L":4,"E":200,"I":8.53e-6},
       "units":{"F":"kN","L":"m","E":"GPa","I":"m4"}}'

curl -s -X POST http://localhost:8000/api/kb/search \
  -H "X-API-Key: amer-dev-admin-key" -H "Content-Type: application/json" \
  -d '{"query":"design flow total head","top_k":3}'
```

## Assistant response

```json
{
  "status": "solved",
  "answer": "Deflection: 0.009379 m (Simply supported beam, central point load).",
  "formula": { "id": "beam-deflection-point", "equation": "delta = F * L^3 / (48 * E * I)", "...": "..." },
  "target": { "key": "delta", "symbol": "delta", "name": "Deflection", "unit": "m" },
  "result": { "value": 0.0093787, "unit": "m", "display": "0.009379 m" },
  "steps": ["Matched formula: ...", "F = 12.00 kN converted to 12,000.0 N.", "..."],
  "inputs": [{ "key": "F", "given": 12, "given_unit": "kN", "canonical": 12000, "canonical_unit": "N" }],
  "missing": [],
  "assumptions": ["Euler-Bernoulli beam theory", "Uniform E and I", "Small deflections", "Load at midspan"],
  "source": "Roark's Formulas for Stress and Strain, 8th ed., table 8.1",
  "confidence": 0.95
}
```

`status` is one of `solved`, `needs-inputs`, `no-match`, `error`. `no-match` and `needs-inputs` never carry a `result`.

## Errors

`400` invalid input or unit dimension mismatch · `401` missing or unknown key · `403` role too low · `404` unknown resource · `413` upload too large · `422` unreadable document · `429` rate limited.
