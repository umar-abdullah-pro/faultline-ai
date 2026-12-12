from collections.abc import Generator
import io
import json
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
from app.models import Analysis
from app.services import analysis_service, investigation_service
from app.services.ai_provider import AIProvider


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
    monkeypatch.setattr(analysis_service, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(investigation_service, "SessionLocal", TestingSessionLocal)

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
        yield client, TestingSessionLocal, proj_resp.json()["id"]

    app.dependency_overrides.clear()
    test_engine.dispose()


def test_create_list_and_get_incident(
    incident_client: tuple[TestClient, sessionmaker[Session], str],
) -> None:
    client, _, project_id = incident_client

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


def test_incident_validation_and_404_errors(
    incident_client: tuple[TestClient, sessionmaker[Session], str],
) -> None:
    client, _, project_id = incident_client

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


class _MockProvider(AIProvider):
    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        return json.dumps(
            {
                "findings": [
                    {
                        "category": "possible_null_reference",
                        "explanation": "x may be undefined before accessing x.id.",
                        "confidence": 0.81,
                        "suggested_fix": "Check if (!x) before returning x.id.",
                        "references": [
                            {
                                "file_path": "src/payment.js",
                                "start_line": 1,
                                "end_line": 1,
                                "reason": "Contains pay()",
                            }
                        ],
                        "supporting_facts": ["Stack frame matched src/payment.js:1"],
                        "limitations": ["Runtime value was not observed"],
                    }
                ]
            }
        )


def test_investigate_incident_and_get_findings_flow(
    incident_client: tuple[TestClient, sessionmaker[Session], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, session_factory, project_id = incident_client
    monkeypatch.setattr(investigation_service, "get_ai_provider", lambda: _MockProvider())

    analyze_resp = client.post(f"/api/v1/projects/{project_id}/analyze")
    assert analyze_resp.status_code == 202
    analysis_id = analyze_resp.json()["analysis_id"]

    inc_resp = client.post(
        f"/api/v1/projects/{project_id}/incidents",
        json={
            "title": "Null reference in pay",
            "stack_trace": "TypeError: Cannot read properties of undefined\n    at pay (src/payment.js:1:33)",
        },
    )
    assert inc_resp.status_code == 201
    incident_id = inc_resp.json()["id"]

    inv_resp = client.post(
        f"/api/v1/incidents/{incident_id}/investigate",
        json={"analysis_id": analysis_id},
    )
    assert inv_resp.status_code == 202
    assert inv_resp.json()["status"] == "investigating"

    findings_resp = client.get(f"/api/v1/incidents/{incident_id}/findings")
    assert findings_resp.status_code == 200
    data = findings_resp.json()
    assert data["status"] == "completed"
    assert len(data["findings"]) == 1
    assert data["findings"][0]["rank"] == 1
    assert data["findings"][0]["category"] == "possible_null_reference"
    assert data["findings"][0]["evidence"]["references"][0]["file_path"] == "src/payment.js"
    assert data["findings"][0]["suggested_fix"] is not None

    # Reject pending analysis
    with session_factory() as db:
        pending_analysis = Analysis(project_id=uuid.UUID(project_id), status="pending")
        db.add(pending_analysis)
        db.commit()
        pending_id = str(pending_analysis.id)

    conflict_resp = client.post(
        f"/api/v1/incidents/{incident_id}/investigate",
        json={"analysis_id": pending_id},
    )
    assert conflict_resp.status_code == 409
    assert conflict_resp.json()["detail"]["code"] == "ANALYSIS_NOT_COMPLETED"
