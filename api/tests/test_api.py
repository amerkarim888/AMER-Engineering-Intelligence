def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_auth_is_enforced(client):
    assert client.get("/api/stats").status_code == 401
    assert client.get("/api/stats", headers={"X-API-Key": "nope"}).status_code == 401


def test_formula_catalogue(client):
    r = client.get("/api/formulas")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] >= 20
    assert "Structural" in body["domains"]


def test_assistant_endpoint(client, viewer_key):
    r = client.post(
        "/api/assistant/query",
        json={"query": "reynolds number with rho=998 kg/m3, v=2 m/s, D=50 mm, mu=0.001 Pa.s"},
        headers={"X-API-Key": viewer_key},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "solved"
    assert body["result"]["value"] > 4000


def test_viewer_cannot_write(client, viewer_key):
    r = client.post("/api/projects", json={"name": "Nope"}, headers={"X-API-Key": viewer_key})
    assert r.status_code == 403


def test_document_upload_and_retrieval(client, engineer_key, viewer_key):
    text = (
        "Transformer Sizing Note\n\n"
        "The substation transformer is rated 1000 kVA at 11 kV / 0.4 kV. "
        "Cooling class ONAN. Impedance 5.75 percent. Protection to IEC 60076.\n"
    )
    r = client.post(
        "/api/documents",
        files={"file": ("transformer-note.txt", text.encode(), "text/plain")},
        headers={"X-API-Key": engineer_key},
    )
    assert r.status_code == 200, r.text
    doc = r.json()
    assert doc["chunks"] >= 1
    assert doc["analysis"]["standards"]

    s = client.post(
        "/api/kb/search",
        json={"query": "transformer impedance kVA"},
        headers={"X-API-Key": viewer_key},
    )
    assert s.status_code == 200
    hits = s.json()["hits"]
    assert hits and "transformer-note.txt" in hits[0]["title"]
    assert s.json()["confidence"] > 0


def test_project_memory_round_trip(client, engineer_key, viewer_key):
    r = client.post(
        "/api/projects",
        json={"name": "Bridge Deck Check", "description": "Test project"},
        headers={"X-API-Key": engineer_key},
    )
    assert r.status_code == 200
    pid = r.json()["id"]

    n = client.post(
        f"/api/projects/{pid}/notes",
        json={"title": "Loads", "body": "Dead load 12 kN/m2, live load 5 kN/m2.", "tags": "loads"},
        headers={"X-API-Key": engineer_key},
    )
    assert n.status_code == 200
    note_id = n.json()["id"]

    mem = client.get(f"/api/projects/{pid}/memory", headers={"X-API-Key": viewer_key})
    assert mem.status_code == 200
    assert any(note["title"] == "Loads" for note in mem.json()["notes"])

    d = client.delete(f"/api/projects/{pid}/notes/{note_id}", headers={"X-API-Key": engineer_key})
    assert d.status_code == 200
    mem2 = client.get(f"/api/projects/{pid}/memory", headers={"X-API-Key": viewer_key})
    assert mem2.json()["summary"]["notes"] == 0


def test_audit_trail_records_writes(client, admin_headers):
    r = client.get("/api/audit", headers=admin_headers)
    assert r.status_code == 200
    actions = {e["action"] for e in r.json()["entries"]}
    assert actions, "writes must be audited"


def test_rate_limit_returns_429(client, viewer_key, monkeypatch):
    from app import main as main_module

    monkeypatch.setattr(main_module, "RATE_LIMIT", 2)
    main_module._buckets.clear()
    headers = {"X-API-Key": viewer_key}
    codes = [
        client.post("/api/kb/search", json={"query": "pump"}, headers=headers).status_code
        for _ in range(4)
    ]
    assert 429 in codes


def test_calculator_accepts_units(client, viewer_key):
    r = client.post(
        "/api/calculator/solve",
        json={
            "formula_id": "beam-deflection-point",
            "target": "delta",
            "inputs": {"F": 12, "L": 4, "E": 200, "I": 8.53e-6},
            "units": {"F": "kN", "L": "m", "E": "GPa", "I": "m4"},
        },
        headers={"X-API-Key": viewer_key},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["result"]["unit"] == "m"
    assert 0.009 < body["result"]["value"] < 0.0098


def test_calculator_rejects_wrong_unit_dimension(client, viewer_key):
    r = client.post(
        "/api/calculator/solve",
        json={
            "formula_id": "axial-stress",
            "target": "sigma",
            "inputs": {"F": 12, "A": 5},
            "units": {"F": "kN", "A": "kN"},
        },
        headers={"X-API-Key": viewer_key},
    )
    assert r.status_code == 400
