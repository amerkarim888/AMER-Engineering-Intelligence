import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_tmp = tempfile.mkdtemp(prefix="amer-test-")
os.environ["AMER_DB_PATH"] = str(Path(_tmp) / "test.db")
os.environ["AMER_DEMO_ADMIN_KEY"] = "test-admin-key"
os.environ["AMER_RATE_LIMIT_PER_MIN"] = "1000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    init_db()
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def admin_headers():
    return {"X-API-Key": "test-admin-key"}


@pytest.fixture(scope="session")
def engineer_key(client, admin_headers):
    r = client.post("/api/users", json={"name": "Test Engineer", "role": "engineer"}, headers=admin_headers)
    assert r.status_code == 200, r.text
    return r.json()["api_key"]


@pytest.fixture(scope="session")
def viewer_key(client, admin_headers):
    r = client.post("/api/users", json={"name": "Test Viewer", "role": "viewer"}, headers=admin_headers)
    assert r.status_code == 200, r.text
    return r.json()["api_key"]
