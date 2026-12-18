import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_db = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"        # isolated database for tests (set BEFORE importing the app)

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def resume_bytes():
    p = ROOT / "sample_data" / "sample_resume.pdf"
    if not p.exists():
        from scripts.make_sample_resume import main
        main(p)
    return p.read_bytes()


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        yield c
