"""AMER Engineering Intelligence — local API.

FastAPI service exposing the verified formula engine, the retrieval index over
uploaded documents and project notes, document ingestion, project memory and a
small role-based access layer. Everything runs against a local SQLite file; no
cloud service is called at runtime.

Run:  uvicorn app.main:app --reload --port 8000   (from the api/ directory)
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

import hashlib
import os
from contextlib import asynccontextmanager
import time
from collections import defaultdict, deque
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import assistant as assistant_service
from . import beam as beam_service
from . import validation as validation_service
from . import documents as doc_service
from . import retrieval
from .auth import ROLES, hash_key, require
from .db import audit, connect, init_db, new_id, now, project_summary, row_to_dict, stats
from .formulas import FORMULAS, domains, get_formula
from .units import UnitError, supported_units, to_canonical

MAX_UPLOAD_BYTES = 12 * 1024 * 1024
RATE_LIMIT = int(os.environ.get("AMER_RATE_LIMIT_PER_MIN", "120"))

app = FastAPI(
    title="AMER Engineering Intelligence API",
    version="0.1.0",
    description=(
        "Local engineering workspace API: verified formula engine, document analysis, "
        "BM25 retrieval with citations, project memory and audit trail. "
        "No Azure/Foundry/Fabric service is called in this phase."
    ),
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get(
        "AMER_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

_buckets: Dict[str, deque] = defaultdict(deque)


def rate_limit(request: Request) -> None:
    key = request.headers.get("X-API-Key") or (request.client.host if request.client else "anon")
    bucket = _buckets[key]
    cutoff = time.time() - 60
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded: slow down and retry in a minute.")
    bucket.append(time.time())


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app.router.lifespan_context = lifespan


# --------------------------------------------------------------------- schemas
class AssistantQuery(BaseModel):
    query: str = Field(min_length=3, max_length=600)
    project_id: Optional[str] = None


class CalcRequest(BaseModel):
    formula_id: str
    target: str
    inputs: Dict[str, float]
    units: Dict[str, str] = Field(default_factory=dict)


class BeamRequest(BaseModel):
    case: str = Field(pattern="^(ss-point|ss-udl|cantilever)$")
    length_m: float = Field(gt=0, le=200)
    e_pa: float = Field(gt=0)
    i_m4: float = Field(gt=0)
    force_n: float = 0.0
    load_n_per_m: float = 0.0
    depth_m: Optional[float] = Field(default=None, gt=0)
    points: int = Field(default=61, ge=11, le=401)


class ConvertRequest(BaseModel):
    value: float
    from_unit: str
    to_unit: str


class ExperimentIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    case_id: str = Field(min_length=1, max_length=40)
    payload: Dict[str, float | int | str]


class ProjectIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=2000)


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20000)
    tags: str = Field(default="", max_length=200)


class KBQuery(BaseModel):
    query: str = Field(min_length=2, max_length=400)
    top_k: int = Field(default=5, ge=1, le=20)


class UserIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    role: str = Field(pattern="^(viewer|engineer|admin)$")


# --------------------------------------------------------------------- meta
@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "amer-engineering-intelligence", "version": app.version, "time": now()}


@app.get("/api/stats")
def stats_endpoint(user: dict = Depends(require("viewer"))) -> dict:
    data = stats()
    data["formulas"] = len(FORMULAS)
    data["domains"] = list(domains())
    data["users"] = len(ROLES)
    return data


@app.get("/api/audit")
def audit_endpoint(limit: int = 25, user: dict = Depends(require("admin"))) -> dict:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM audit ORDER BY ts DESC LIMIT ?", (min(limit, 200),)).fetchall()
    return {"entries": [row_to_dict(r) for r in rows]}


# --------------------------------------------------------------------- formulas
@app.get("/api/formulas")
def list_formulas(domain: Optional[str] = None, q: Optional[str] = None) -> dict:
    items = [f for f in FORMULAS if not domain or f.domain.lower() == domain.lower()]
    if q:
        needle = q.lower()
        items = [f for f in items if needle in f.name.lower() or needle in " ".join(f.tags).lower()]
    return {
        "count": len(items),
        "domains": list(domains()),
        "formulas": [
            {
                "id": f.id,
                "name": f.name,
                "domain": f.domain,
                "equation": f.equation,
                "description": f.description,
                "variables": [
                    {"key": v.key, "symbol": v.symbol, "name": v.name, "unit": v.unit}
                    for v in f.variables
                ],
                "assumptions": list(f.assumptions),
                "source": f.source,
            }
            for f in items
        ],
    }


@app.get("/api/formulas/{formula_id}")
def formula_detail(formula_id: str) -> dict:
    try:
        return assistant_service._formula_dict(get_formula(formula_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/api/units")
def units_endpoint() -> dict:
    return {"units": supported_units()}


@app.post("/api/convert")
def convert_endpoint(payload: ConvertRequest) -> dict:
    try:
        return assistant_service.convert(payload.value, payload.from_unit, payload.to_unit)
    except (UnitError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# --------------------------------------------------------------------- assistant
@app.post("/api/assistant/query")
def assistant_query(payload: AssistantQuery, user: dict = Depends(require("viewer")), _=Depends(rate_limit)) -> dict:
    try:
        result = assistant_service.answer(payload.query)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if result.get("status") == "solved" and payload.project_id:
        formula = result["formula"]
        with connect() as conn:
            conn.execute(
                "INSERT INTO calculations (id, project_id, formula_id, target, inputs, result, unit, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (
                    new_id("calc"),
                    payload.project_id,
                    formula["id"],
                    result["target"]["key"],
                    str({i["key"]: i["canonical"] for i in result["inputs"]}),
                    result["result"]["value"],
                    result["result"]["unit"],
                    now(),
                ),
            )
        audit(user["name"], "assistant.solve", f"{formula['id']} -> {result['result']['display']}")
    return result


@app.post("/api/calculator/solve")
def calculator_solve(payload: CalcRequest, user: dict = Depends(require("viewer"))) -> dict:
    try:
        formula_obj = get_formula(payload.formula_id)
        canonical: Dict[str, float] = {}
        for key, value in payload.inputs.items():
            var = formula_obj.variable(key)
            unit = payload.units.get(key) or var.unit
            canonical[key] = to_canonical(float(value), unit, var.dimension)
        solved = assistant_service.solve(payload.formula_id, payload.target, canonical)
    except UnitError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    formula = solved["formula"]
    audit(user["name"], "calculator.solve", f"{formula.id}:{payload.target}")
    return {
        "formula": assistant_service._formula_dict(formula),
        "target": payload.target,
        "result": {"value": solved["value"], "unit": solved["unit"], "display": solved["display"]},
        "inputs": canonical,
        "source": formula.source,
        "assumptions": list(formula.assumptions),
    }


@app.get("/api/validation")
def validation_report() -> dict:
    """Independent checks on the beam engine, with the error against each reference."""
    return validation_service.validate()


@app.get("/api/beam/cases")
def beam_cases() -> dict:
    return {
        "cases": [
            {"id": key, "name": value["name"], "short": value["short"], "requires": list(value["requires"])}
            for key, value in beam_service.CASES.items()
        ],
        "assumptions": list(beam_service.ASSUMPTIONS),
    }


@app.post("/api/beam/analyse")
def beam_analyse(payload: BeamRequest, user: dict = Depends(require("viewer")), _=Depends(rate_limit)) -> dict:
    """Shear, moment and deflected shape from the engine, for the live beam lab."""
    try:
        result = beam_service.analyse(
            payload.case,
            payload.length_m,
            payload.e_pa,
            payload.i_m4,
            F=payload.force_n,
            w=payload.load_n_per_m,
            points=payload.points,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return beam_service.summary(result, payload.e_pa, payload.i_m4, payload.depth_m)


# ------------------------------------------------------------------ experiments
@app.get("/api/experiments")
def list_experiments(user: dict = Depends(require("viewer"))) -> dict:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM experiments ORDER BY created_at DESC LIMIT 100").fetchall()
    import json

    return {
        "count": len(rows),
        "experiments": [{**row_to_dict(r), "payload": json.loads(r["payload"])} for r in rows],
    }


@app.post("/api/experiments")
def save_experiment(payload: ExperimentIn, user: dict = Depends(require("engineer"))) -> dict:
    """Store one beam experiment so it can be reopened exactly as it was."""
    import json

    allowed = {"case", "length_m", "e_pa", "i_m4", "force_n", "load_n_per_m", "depth_m", "points", "material", "mode"}
    body = {k: v for k, v in payload.payload.items() if k in allowed}
    if "case" not in body:
        raise HTTPException(status_code=400, detail="The saved payload must include the case.")
    eid = new_id("exp")
    with connect() as conn:
        conn.execute(
            "INSERT INTO experiments (id, name, case_id, payload, created_at) VALUES (?,?,?,?,?)",
            (eid, payload.name, payload.case_id, json.dumps(body), now()),
        )
    audit(user["name"], "experiment.save", payload.name)
    return {"id": eid, "name": payload.name, "case_id": payload.case_id, "payload": body}


@app.get("/api/experiments/{experiment_id}")
def get_experiment(experiment_id: str, user: dict = Depends(require("viewer"))) -> dict:
    import json

    with connect() as conn:
        row = conn.execute("SELECT * FROM experiments WHERE id=?", (experiment_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    data = row_to_dict(row)
    data["payload"] = json.loads(data["payload"])
    return data


@app.delete("/api/experiments/{experiment_id}")
def delete_experiment(experiment_id: str, user: dict = Depends(require("engineer"))) -> dict:
    with connect() as conn:
        cur = conn.execute("DELETE FROM experiments WHERE id=?", (experiment_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    audit(user["name"], "experiment.delete", experiment_id)
    return {"deleted": experiment_id}


# --------------------------------------------------------------------- documents
@app.post("/api/documents")
async def upload_document(
    file: UploadFile = File(...),
    project_id: Optional[str] = Form(default=None),
    user: dict = Depends(require("engineer")),
) -> dict:
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File larger than the 12 MB local limit.")
    if not data:
        raise HTTPException(status_code=400, detail="Empty file.")
    try:
        pages, engine = doc_service.extract(file.filename or "upload", data)
    except doc_service.ExtractionError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    analysis = doc_service.analyse(pages)
    chunks = doc_service.chunk_pages(pages)
    doc_id = new_id("doc")
    with connect() as conn:
        if project_id:
            row = conn.execute("SELECT id FROM projects WHERE id=?", (project_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Project not found.")
        else:
            row = conn.execute("SELECT id FROM projects ORDER BY created_at LIMIT 1").fetchone()
            project_id = row["id"] if row else None
        conn.execute(
            "INSERT INTO documents (id, project_id, filename, mime, byte_size, sha256, pages, text, analysis, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                doc_id,
                project_id or "",
                file.filename or "upload",
                file.content_type or "application/octet-stream",
                len(data),
                hashlib.sha256(data).hexdigest(),
                len(pages),
                "\n".join(pages)[:2_000_000],
                __import__("json").dumps(analysis),
                now(),
            ),
        )
        for c in chunks:
            conn.execute(
                "INSERT INTO chunks (id, document_id, project_id, page, ordinal, text) VALUES (?,?,?,?,?,?)",
                (new_id("chk"), doc_id, project_id or "", c["page"], c["ordinal"], c["text"]),
            )
    audit(user["name"], "document.upload", f"{file.filename} ({len(chunks)} chunks, {engine})")
    return {
        "id": doc_id,
        "filename": file.filename,
        "project_id": project_id,
        "pages": len(pages),
        "chunks": len(chunks),
        "extraction": engine,
        "analysis": analysis,
    }


@app.get("/api/documents")
def list_documents(project_id: Optional[str] = None, user: dict = Depends(require("viewer"))) -> dict:
    sql = "SELECT id, project_id, filename, mime, byte_size, pages, created_at, analysis FROM documents"
    args: tuple = ()
    if project_id:
        sql += " WHERE project_id=?"
        args = (project_id,)
    sql += " ORDER BY created_at DESC"
    with connect() as conn:
        rows = conn.execute(sql, args).fetchall()
    import json

    out = []
    for r in rows:
        d = row_to_dict(r)
        d["analysis"] = json.loads(d.get("analysis") or "{}")
        out.append(d)
    return {"count": len(out), "documents": out}


@app.delete("/api/documents/{document_id}")
def delete_document(document_id: str, user: dict = Depends(require("engineer"))) -> dict:
    with connect() as conn:
        cur = conn.execute("DELETE FROM documents WHERE id=?", (document_id,))
        conn.execute("DELETE FROM chunks WHERE document_id=?", (document_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Document not found.")
    audit(user["name"], "document.delete", document_id)
    return {"deleted": document_id}


# --------------------------------------------------------------------- knowledge base
def _corpus() -> List[dict]:
    with connect() as conn:
        doc_rows = conn.execute(
            "SELECT c.id, c.document_id, c.page, c.ordinal, c.text, d.filename AS document_title "
            "FROM chunks c JOIN documents d ON d.id = c.document_id"
        ).fetchall()
        note_rows = conn.execute("SELECT id, project_id, title, body FROM notes").fetchall()
    corpus = retrieval.build_corpus([row_to_dict(r) for r in doc_rows])
    for n in note_rows:
        n = row_to_dict(n)
        corpus.append(
            {
                "id": f"note:{n['id']}",
                "document_id": f"note:{n['id']}",
                "document_title": f"Note — {n['title']}",
                "page": 0,
                "ordinal": 0,
                "text": n["body"],
            }
        )
    return corpus


@app.post("/api/kb/search")
def kb_search(payload: KBQuery, user: dict = Depends(require("viewer")), _=Depends(rate_limit)) -> dict:
    corpus = _corpus()
    index = retrieval.BM25Index(corpus)
    hits = index.search(payload.query, top_k=payload.top_k)
    conf = retrieval.confidence(payload.query, hits)
    return {
        "query": payload.query,
        "method": "BM25 (k1=1.5, b=0.75) with query expansion and citation tracking",
        "corpus_size": len(corpus),
        "confidence": conf,
        "confidence_note": "Heuristic ranking signal (term coverage + score gap), not a calibrated probability.",
        "hits": [
            {
                "document_id": h.document_id,
                "title": h.document_title,
                "page": h.page,
                "chunk_id": h.chunk_id,
                "score": h.score,
                "matched_terms": h.matched_terms,
                "snippet": retrieval.snippet(h.text, payload.query),
            }
            for h in hits
        ],
    }


# --------------------------------------------------------------------- projects & memory
@app.get("/api/projects")
def list_projects(user: dict = Depends(require("viewer"))) -> dict:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
        out = []
        for r in rows:
            d = row_to_dict(r)
            d.update(project_summary(conn, d["id"]))
            out.append(d)
    return {"count": len(out), "projects": out}


@app.post("/api/projects")
def create_project(payload: ProjectIn, user: dict = Depends(require("engineer"))) -> dict:
    pid = new_id("prj")
    with connect() as conn:
        conn.execute(
            "INSERT INTO projects (id, name, description, created_at, updated_at) VALUES (?,?,?,?,?)",
            (pid, payload.name, payload.description, now(), now()),
        )
    audit(user["name"], "project.create", payload.name)
    return {"id": pid, "name": payload.name, "description": payload.description}


@app.get("/api/projects/{project_id}/memory")
def project_memory(project_id: str, user: dict = Depends(require("viewer"))) -> dict:
    with connect() as conn:
        project = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found.")
        notes = [row_to_dict(r) for r in conn.execute(
            "SELECT * FROM notes WHERE project_id=? ORDER BY created_at DESC", (project_id,)
        ).fetchall()]
        calcs = [row_to_dict(r) for r in conn.execute(
            "SELECT * FROM calculations WHERE project_id=? ORDER BY created_at DESC LIMIT 50", (project_id,)
        ).fetchall()]
        docs = [row_to_dict(r) for r in conn.execute(
            "SELECT id, filename, pages, created_at FROM documents WHERE project_id=? ORDER BY created_at DESC",
            (project_id,),
        ).fetchall()]
    return {
        "project": row_to_dict(project),
        "notes": notes,
        "calculations": calcs,
        "documents": docs,
        "summary": {"notes": len(notes), "calculations": len(calcs), "documents": len(docs)},
    }


@app.post("/api/projects/{project_id}/notes")
def add_note(project_id: str, payload: NoteIn, user: dict = Depends(require("engineer"))) -> dict:
    nid = new_id("note")
    with connect() as conn:
        if not conn.execute("SELECT id FROM projects WHERE id=?", (project_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Project not found.")
        conn.execute(
            "INSERT INTO notes (id, project_id, title, body, tags, created_at) VALUES (?,?,?,?,?,?)",
            (nid, project_id, payload.title, payload.body, payload.tags, now()),
        )
        conn.execute("UPDATE projects SET updated_at=? WHERE id=?", (now(), project_id))
    audit(user["name"], "note.create", payload.title)
    return {"id": nid, "project_id": project_id, "title": payload.title}


@app.delete("/api/projects/{project_id}/notes/{note_id}")
def delete_note(project_id: str, note_id: str, user: dict = Depends(require("engineer"))) -> dict:
    """User-controlled deletion of stored memory, as required for project memory."""
    with connect() as conn:
        cur = conn.execute("DELETE FROM notes WHERE id=? AND project_id=?", (note_id, project_id))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Note not found.")
    audit(user["name"], "note.delete", note_id)
    return {"deleted": note_id}


# --------------------------------------------------------------------- users
@app.get("/api/users")
def list_users(user: dict = Depends(require("admin"))) -> dict:
    with connect() as conn:
        rows = conn.execute("SELECT id, name, role, created_at FROM users ORDER BY created_at").fetchall()
    return {"users": [row_to_dict(r) for r in rows]}


@app.post("/api/users")
def create_user(payload: UserIn, user: dict = Depends(require("admin"))) -> dict:
    """Create a local API key. The raw key is returned once and never stored."""
    raw = f"amer_{os.urandom(18).hex()}"
    uid = new_id("usr")
    with connect() as conn:
        conn.execute(
            "INSERT INTO users (id, name, role, key_hash, created_at) VALUES (?,?,?,?,?)",
            (uid, payload.name, payload.role, hash_key(raw), now()),
        )
    audit(user["name"], "user.create", f"{payload.name}:{payload.role}")
    return {"id": uid, "name": payload.name, "role": payload.role, "api_key": raw}
