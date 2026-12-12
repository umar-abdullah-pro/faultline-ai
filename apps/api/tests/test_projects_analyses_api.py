from collections.abc import Generator
import io
from pathlib import Path
import zipfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.session import Base, get_db
from app.main import app
from app.models import SourceFile
from app.services import analysis_service


def _sample_repo_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "payment-demo/src/server.js",
            "import { charge } from './payment';\nexport function start() { return charge(null); }\n",
        )
        zf.writestr(
            "payment-demo/src/payment.js",
            "export function charge(payment) {\n  return payment.amount;\n}\n",
        )
        zf.writestr("payment-demo/.env", "GEMINI_API_KEY=should_not_exist\n")
    return buf.getvalue()


@pytest.fixture
def integration_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, sessionmaker[Session], Path], None, None]:
    db_file = tmp_path / "test.db"
    storage_dir = tmp_path / "storage"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    monkeypatch.setattr(settings, "project_storage_dir", str(storage_dir))
    monkeypatch.setattr(analysis_service, "SessionLocal", TestingSessionLocal)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc, TestingSessionLocal, storage_dir
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_project_upload_analysis_content_and_delete_flow(
    integration_client: tuple[TestClient, sessionmaker[Session], Path],
) -> None:
    client, session_factory, storage_dir = integration_client

    # 1. Upload repository ZIP
    resp = client.post(
        "/api/v1/projects",
        data={"name": "payment-demo"},
        files={"file": ("payment-demo.zip", _sample_repo_zip(), "application/zip")},
    )
    assert resp.status_code == 201
    created = resp.json()
    project_id = created["id"]
    assert created["name"] == "payment-demo"
    assert created["language"] == "javascript"
    assert created["status"] == "uploaded"

    project_dir = storage_dir / project_id
    assert (project_dir / "src/server.js").is_file()
    assert not (project_dir / ".env").exists()

    # 2. List & get project
    list_resp = client.get("/api/v1/projects")
    assert list_resp.status_code == 200
    assert len(list_resp.json()["items"]) == 1

    detail_resp = client.get(f"/api/v1/projects/{project_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == project_id

    # 3. Start analysis (FastAPI BackgroundTasks executes synchronously in TestClient)
    analyze_resp = client.post(
        f"/api/v1/projects/{project_id}/analyze",
        json={"include_call_graph": True, "include_dependencies": True},
    )
    assert analyze_resp.status_code == 202
    analysis_id = analyze_resp.json()["analysis_id"]

    status_resp = client.get(f"/api/v1/analyses/{analysis_id}")
    assert status_resp.status_code == 200
    analysis_data = status_resp.json()
    assert analysis_data["status"] == "completed"
    assert analysis_data["statistics"]["files_discovered"] == 2
    assert analysis_data["statistics"]["files_parsed"] == 2
    assert analysis_data["statistics"]["symbols_extracted"] == 2
    assert analysis_data["statistics"]["dependencies_found"] == 1
    assert len(analysis_data["diagnostics"]["unresolved_imports"]) == 0

    # 3b. Retrieve module dependency and approximate call graphs
    graph_resp = client.get(f"/api/v1/analyses/{analysis_id}/graph")
    assert graph_resp.status_code == 200
    graph_data = graph_resp.json()
    assert graph_data["metadata"] == {
        "graph_type": "module_dependency",
        "is_approximate": False,
    }
    assert len(graph_data["nodes"]) == 2
    assert len(graph_data["edges"]) == 1
    assert graph_data["edges"][0]["type"] == "imports"

    call_graph_resp = client.get(
        f"/api/v1/analyses/{analysis_id}/graph?graph_type=function_call"
    )
    assert call_graph_resp.status_code == 200
    call_graph_data = call_graph_resp.json()
    assert call_graph_data["metadata"] == {
        "graph_type": "function_call",
        "is_approximate": True,
    }
    assert len(call_graph_data["edges"]) == 1
    assert call_graph_data["edges"][0]["type"] == "calls"

    # 4. List project analyses
    analyses_resp = client.get(f"/api/v1/projects/{project_id}/analyses")
    assert analyses_resp.status_code == 200
    assert len(analyses_resp.json()["items"]) == 1

    # 5. Bounded file content retrieval
    with session_factory() as db:
        payment_file = db.scalar(
            select(SourceFile).where(SourceFile.file_path == "src/payment.js")
        )
        assert payment_file is not None
        file_id = str(payment_file.id)

    content_resp = client.get(
        f"/api/v1/projects/{project_id}/files/{file_id}/content?start_line=1&end_line=2"
    )
    assert content_resp.status_code == 200
    assert content_resp.json()["file_path"] == "src/payment.js"
    assert "export function charge" in content_resp.json()["content"]

    # 6. Delete project removes DB records and controlled local directory
    del_resp = client.delete(f"/api/v1/projects/{project_id}")
    assert del_resp.status_code == 204
    assert not project_dir.exists()
    assert client.get(f"/api/v1/projects/{project_id}").status_code == 404


def test_upload_traversal_zip_returns_422(
    integration_client: tuple[TestClient, sessionmaker[Session], Path],
) -> None:
    client, _, storage_dir = integration_client
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../escape.js", "console.log(1);")

    resp = client.post(
        "/api/v1/projects",
        data={"name": "bad-zip"},
        files={"file": ("bad.zip", buf.getvalue(), "application/zip")},
    )
    assert resp.status_code == 422
    assert resp.json()["detail"]["code"] == "INVALID_ARCHIVE"
    if storage_dir.exists():
        assert list(storage_dir.iterdir()) == []
