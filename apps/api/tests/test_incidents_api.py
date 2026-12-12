from collections.abc import Generator
import io
from pathlib import Path
import uuid
import zipfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.session import Base, get_db
from app.main import app


@pytest.fixture
def incident_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, str], None, None]:
    db_file = tmp_path / "incident_test.db"
    storage_dir = tmp_path / "storage"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr(settings, "project_storage_dir", str(storage_dir))

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("demo/src/payment.js", "export function pay(x) { return x.id; }\n")

        proj_resp = client.post(
            "/api/v1/projects",
            data={"name": "payment-demo"},
            files={"file": ("demo.zip", buf.getvalue(), "application/zip")},
        )
        assert proj_resp.status_code == 201
        yield client, proj_resp.json()["id"]

    app.dependency_overrides.clear()
    test_engine.dispose()


def test_create_list_and_get_incident(incident_client: tuple[TestClient, str]) -> None:
    client, project_id = incident_client

    create_resp = client.post(
        f"/api/v1/projects/{project_id}/incidents",
        json={
            "title": "Payment processing failure",
            "stack_trace": "TypeError: Cannot read properties of undefined\n    at pay (src/payment.js:1:33)",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["project_id"] == project_id
    assert created["title"] == "Payment processing failure"
    assert created["status"] == "submitted"
    incident_id = created["id"]

    list_resp = client.get(f"/api/v1/projects/{project_id}/incidents")
    assert list_resp.status_code == 200
    assert len(list_resp.json()["items"]) == 1
    assert list_resp.json()["items"][0]["id"] == incident_id

    get_resp = client.get(f"/api/v1/incidents/{incident_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["stack_trace"].startswith("TypeError:")


def test_incident_validation_and_404_errors(incident_client: tuple[TestClient, str]) -> None:
    client, project_id = incident_client

    empty_resp = client.post(
        f"/api/v1/projects/{project_id}/incidents",
        json={"title": "   ", "stack_trace": "Error"},
    )
    assert empty_resp.status_code == 422
    assert empty_resp.json()["detail"]["code"] == "INVALID_REQUEST"

    missing_proj = client.post(
        f"/api/v1/projects/{uuid.uuid4()}/incidents",
        json={"title": "Err", "stack_trace": "Error"},
    )
    assert missing_proj.status_code == 404
    assert missing_proj.json()["detail"]["code"] == "PROJECT_NOT_FOUND"

    missing_inc = client.get(f"/api/v1/incidents/{uuid.uuid4()}")
    assert missing_inc.status_code == 404
    assert missing_inc.json()["detail"]["code"] == "INCIDENT_NOT_FOUND"
