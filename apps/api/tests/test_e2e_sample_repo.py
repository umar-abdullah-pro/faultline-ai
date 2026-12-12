from collections.abc import Generator
import io
import json
from pathlib import Path
import zipfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import REPO_ROOT, settings
from app.db.session import Base, get_db
from app.main import app
from app.services import analysis_service, investigation_service
from app.services.ai_provider import AIProvider


class _E2EMockProvider(AIProvider):
    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        assert "processPayment" in user_prompt
        assert "GEMINI_API_KEY" not in user_prompt
        return json.dumps(
            {
                "findings": [
                    {
                        "category": "possible_null_reference",
                        "explanation": "processPayment reads order.payment.amount without verifying order or order.payment exists.",
                        "confidence": 0.9,
                        "suggested_fix": "Validate order?.payment before reading amount.",
                        "references": [
                            {
                                "file_path": "src/payment.js",
                                "start_line": 3,
                                "end_line": 7,
                                "reason": "Dereferences order.payment.amount",
                            }
                        ],
                        "supporting_facts": [
                            "Stack frame matched processPayment at src/payment.js:5",
                            "src/server.js calls processPayment(order)",
                        ],
                        "limitations": [
                            "Runtime req.body payload was not observed."
                        ],
                    }
                ]
            }
        )


@pytest.fixture
def e2e_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, Path], None, None]:
    db_file = tmp_path / "e2e.db"
    storage_dir = tmp_path / "storage"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    monkeypatch.setattr(settings, "project_storage_dir", str(storage_dir))
    monkeypatch.setattr(settings, "gemini_api_key", "super-secret-gemini-key")
    monkeypatch.setattr(analysis_service, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(investigation_service, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(investigation_service, "get_ai_provider", lambda: _E2EMockProvider())

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, storage_dir
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_full_sample_payment_demo_e2e_and_security(
    e2e_client: tuple[TestClient, Path],
) -> None:
    client, storage_dir = e2e_client
    sample_dir = REPO_ROOT / "sample-projects" / "payment-demo"
    stack_trace = (sample_dir / "SAMPLE_STACK_TRACE.txt").read_text(encoding="utf-8")

    # Build ZIP from sample-projects/payment-demo + inject .env secret to verify exclusion
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sample_dir.rglob("*"):
            if file_path.is_file():
                rel = file_path.relative_to(sample_dir.parent).as_posix()
                zf.write(file_path, arcname=rel)
        zf.writestr("payment-demo/.env", "SECRET_TOKEN=must-never-leak\n")

    # 1. Upload ZIP
    upload_resp = client.post(
        "/api/v1/projects",
        data={"name": "payment-demo"},
        files={"file": ("payment-demo.zip", buf.getvalue(), "application/zip")},
    )
    assert upload_resp.status_code == 201
    project_id = upload_resp.json()["id"]

    # Security check: .env was excluded from controlled storage
    project_dir = storage_dir / project_id
    assert not (project_dir / ".env").exists()
    assert (project_dir / "src/payment.js").is_file()

    # 2. Analyze repository
    analyze_resp = client.post(
        f"/api/v1/projects/{project_id}/analyze",
        json={"include_call_graph": True, "include_dependencies": True},
    )
    assert analyze_resp.status_code == 202
    analysis_id = analyze_resp.json()["analysis_id"]

    status_resp = client.get(f"/api/v1/analyses/{analysis_id}")
    assert status_resp.status_code == 200
    stats = status_resp.json()["statistics"]
    assert stats["files_discovered"] == 3
    assert stats["files_parsed"] == 3
    assert stats["symbols_extracted"] == 3
    assert stats["dependencies_found"] == 2

    # 3. Verify dependency graph
    graph_resp = client.get(f"/api/v1/analyses/{analysis_id}/graph")
    assert graph_resp.status_code == 200
    graph_data = graph_resp.json()
    assert len(graph_data["nodes"]) == 3
    assert len(graph_data["edges"]) == 2
    assert graph_data["metadata"]["is_approximate"] is False

    node_id_by_path = {node["label"]: node["id"] for node in graph_data["nodes"]}

    # 4. Submit stack trace and investigate
    inc_resp = client.post(
        f"/api/v1/projects/{project_id}/incidents",
        json={"title": "Checkout null payment crash", "stack_trace": stack_trace},
    )
    assert inc_resp.status_code == 201
    incident_id = inc_resp.json()["id"]

    inv_resp = client.post(
        f"/api/v1/incidents/{incident_id}/investigate",
        json={"analysis_id": analysis_id},
    )
    assert inv_resp.status_code == 202

    findings_resp = client.get(f"/api/v1/incidents/{incident_id}/findings")
    assert findings_resp.status_code == 200
    findings_body = findings_resp.json()
    assert findings_body["status"] == "completed"
    assert len(findings_body["findings"]) == 1

    # Security check: AI credentials never appear in API responses
    serialized = findings_resp.text
    assert "super-secret-gemini-key" not in serialized
    assert "must-never-leak" not in serialized

    finding = findings_body["findings"][0]
    ref = finding["evidence"]["references"][0]
    assert ref["file_path"] == "src/payment.js"

    # 5. Inspect source snippet via content endpoint
    file_id = node_id_by_path[ref["file_path"]]
    content_resp = client.get(
        f"/api/v1/projects/{project_id}/files/{file_id}/content"
        f"?start_line={ref['start_line']}&end_line={ref['end_line']}"
    )
    assert content_resp.status_code == 200
    assert "order.payment.amount" in content_resp.json()["content"]
