from collections.abc import Generator
import io
from pathlib import Path
import zipfile

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.session import Base
from app.models import Analysis, Project, SourceFile
from app.services.analysis_service import execute_analysis
from app.services.evidence_service import retrieve_incident_evidence
from app.services.project_service import create_project_from_zip


@pytest.fixture
def evidence_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[Session, Project, Analysis], None, None]:
    storage_dir = tmp_path / "storage"
    monkeypatch.setattr(settings, "project_storage_dir", str(storage_dir))

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "demo/src/server.js",
            "import { charge } from './payment';\nexport function start(order) {\n  return charge(order);\n}\n",
        )
        zf.writestr(
            "demo/src/payment.js",
            "import { isValid } from './validator';\nexport function charge(payment) {\n  if (!isValid(payment)) return null;\n  return payment.amount;\n}\n",
        )
        zf.writestr(
            "demo/src/validator.js",
            "export function isValid(obj) {\n  return Boolean(obj);\n}\n",
        )

    db = TestingSession()
    project = create_project_from_zip(db, "payment-demo", buf.getvalue())
    analysis = Analysis(project_id=project.id, status="pending")
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    execute_analysis(db, analysis.id)

    yield db, project, analysis

    db.close()
    engine.dispose()


def test_retrieves_matched_snippets_symbols_and_dependency_context(
    evidence_db: tuple[Session, Project, Analysis],
) -> None:
    db, project, analysis = evidence_db
    trace = """TypeError: Cannot read properties of undefined (reading 'amount')
    at charge (/usr/src/app/src/payment.js:4:18)
    at start (/usr/src/app/src/server.js:3:10)
    at unknownFn (/usr/src/app/src/missing.js:9:1)
    at processTicks (node:internal/process/task_queues:95:5)
"""

    bundle = retrieve_incident_evidence(
        db,
        project_id=project.id,
        stack_trace=trace,
        analysis_id=analysis.id,
    )

    snippet_paths = [s.file_path for s in bundle.matched_snippets]
    assert "src/payment.js" in snippet_paths
    assert "src/server.js" in snippet_paths
    # Direct dependency neighbor src/validator.js should be pulled in
    assert "src/validator.js" in snippet_paths

    pay_snippet = next(s for s in bundle.matched_snippets if s.file_path == "src/payment.js")
    assert pay_snippet.start_line == 1
    assert pay_snippet.end_line == 5
    assert "return payment.amount;" in pay_snippet.content
    assert any("charge" in sym for sym in pay_snippet.enclosing_symbols)

    assert len(bundle.unmatched_frames) == 1
    assert bundle.unmatched_frames[0]["file_path"] == "/usr/src/app/src/missing.js"

    assert any(
        m.source_file == "src/payment.js" and m.target_file == "src/validator.js"
        for m in bundle.related_modules
    )

    prompt_dict = bundle.to_prompt_dict()
    assert len(prompt_dict["code_snippets"]) == 3


def test_handles_out_of_range_lines_and_missing_files_gracefully(
    evidence_db: tuple[Session, Project, Analysis],
) -> None:
    db, project, analysis = evidence_db
    trace = """Error: Bad line
    at charge (C:\\work\\src\\payment.js:999:1)
"""
    bundle = retrieve_incident_evidence(
        db,
        project_id=project.id,
        stack_trace=trace,
        analysis_id=analysis.id,
    )

    assert len(bundle.matched_snippets) >= 1
    pay_snippet = next(s for s in bundle.matched_snippets if s.file_path == "src/payment.js")
    sf = db.scalar(select(SourceFile).where(SourceFile.file_path == "src/payment.js"))
    assert sf is not None
    assert 1 <= pay_snippet.start_line <= pay_snippet.end_line <= sf.line_count
    assert any("outside file bounds" in lim for lim in bundle.limitations)

    no_match_bundle = retrieve_incident_evidence(
        db,
        project_id=project.id,
        stack_trace="Error: No frames here",
        analysis_id=analysis.id,
    )
    assert no_match_bundle.matched_snippets == []
    assert len(no_match_bundle.limitations) >= 1
