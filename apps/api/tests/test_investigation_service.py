from collections.abc import Generator
import io
import json
from pathlib import Path
import zipfile

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.session import Base
from app.models import Analysis, Finding, Incident, Project
from app.services.ai_provider import AIProvider, AIProviderError
from app.services.analysis_service import execute_analysis
from app.services.incident_service import create_incident
from app.services.investigation_service import (
    execute_investigation,
    parse_and_validate_findings,
)
from app.services.project_service import create_project_from_zip


class StubAIProvider(AIProvider):
    """Test double returning predetermined raw text or raising AIProviderError."""

    def __init__(self, response: str | Exception) -> None:
        self._response = response

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        if isinstance(self._response, Exception):
            raise self._response
        return self._response


@pytest.fixture
def inv_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[Session, Project, Analysis, Incident], None, None]:
    storage_dir = tmp_path / "storage"
    monkeypatch.setattr(settings, "project_storage_dir", str(storage_dir))

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "demo/src/payment.js",
            "export function charge(payment) {\n  return payment.amount;\n}\n",
        )

    db = TestingSession()
    project = create_project_from_zip(db, "payment-demo", buf.getvalue())
    analysis = Analysis(project_id=project.id, status="pending")
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    execute_analysis(db, analysis.id)

    incident = create_incident(
        db,
        project_id=project.id,
        title="Payment null deref",
        stack_trace="TypeError: Cannot read properties of undefined\n    at charge (/app/src/payment.js:2:17)",
    )

    yield db, project, analysis, incident

    db.close()
    engine.dispose()


def test_valid_structured_response_persists_ranked_findings_and_strips_unknown_refs(
    inv_db: tuple[Session, Project, Analysis, Incident],
) -> None:
    db, _, analysis, incident = inv_db

    raw = """```json
    {
      "findings": [
        {
          "category": "secondary_issue",
          "explanation": "Caller may pass undefined.",
          "confidence": 0.45,
          "suggested_fix": "Check caller inputs.",
          "references": [
            {"file_path": "src/fabricated.js", "start_line": 1, "end_line": 5}
          ],
          "supporting_facts": ["Observed in trace"],
          "limitations": ["Caller source missing"]
        },
        {
          "category": "possible_null_reference",
          "explanation": "charge() accesses payment.amount without null guard.",
          "confidence": 0.85,
          "suggested_fix": "Guard if (!payment) before accessing payment.amount.",
          "references": [
            {"file_path": "src/payment.js", "start_line": 1, "end_line": 3, "reason": "Failing function"},
            {"file_path": "src/payment.js", "start_line": 999, "end_line": 1005}
          ],
          "supporting_facts": ["Stack frame points to src/payment.js:2"],
          "limitations": ["Runtime argument value was not observed"]
        }
      ]
    }
    ```"""

    updated = execute_investigation(
        db,
        incident_id=incident.id,
        analysis_id=analysis.id,
        provider=StubAIProvider(raw),
    )

    assert updated.status == "completed"
    persisted = list(
        db.scalars(
            select(Finding).where(Finding.incident_id == incident.id).order_by(Finding.rank.asc())
        ).all()
    )
    assert len(persisted) == 2

    # Highest confidence should be ranked #1
    top = persisted[0]
    assert top.rank == 1
    assert top.category == "possible_null_reference"
    assert top.file_id is not None
    assert len(top.evidence["references"]) == 1
    assert top.evidence["references"][0]["file_path"] == "src/payment.js"
    assert any("out-of-range" in lim for lim in top.evidence["limitations"])

    second = persisted[1]
    assert second.rank == 2
    assert second.file_id is None
    assert second.evidence["references"] == []
    assert any("unknown file" in lim for lim in second.evidence["limitations"])


@pytest.mark.parametrize(
    "bad_payload",
    [
        "not json at all",
        json.dumps({"findings": []}),
        json.dumps({"findings": [{"category": "bug"}]}),  # missing explanation
        json.dumps(
            {
                "findings": [
                    {
                        "category": "bug",
                        "explanation": "x",
                        "confidence": 1.5,
                    }
                ]
            }
        ),
        json.dumps(
            {
                "findings": [
                    {
                        "category": "bug",
                        "explanation": "x",
                        "confidence": -0.1,
                    }
                ]
            }
        ),
    ],
)
def test_invalid_ai_output_fails_safely_without_persisting_findings(
    inv_db: tuple[Session, Project, Analysis, Incident],
    bad_payload: str,
) -> None:
    db, _, analysis, incident = inv_db

    updated = execute_investigation(
        db,
        incident_id=incident.id,
        analysis_id=analysis.id,
        provider=StubAIProvider(bad_payload),
    )

    assert updated.status == "failed"
    persisted = list(db.scalars(select(Finding).where(Finding.incident_id == incident.id)).all())
    assert persisted == []


@pytest.mark.parametrize(
    "provider_exc",
    [
        AIProviderError("Gemini provider request timed out."),
        AIProviderError("Gemini provider authentication failed."),
    ],
)
def test_provider_failures_mark_incident_failed_without_crashing(
    inv_db: tuple[Session, Project, Analysis, Incident],
    provider_exc: AIProviderError,
) -> None:
    db, _, analysis, incident = inv_db

    updated = execute_investigation(
        db,
        incident_id=incident.id,
        analysis_id=analysis.id,
        provider=StubAIProvider(provider_exc),
    )
    assert updated.status == "failed"


def test_empty_evidence_context_still_completes_safely(
    inv_db: tuple[Session, Project, Analysis, Incident],
) -> None:
    db, project, analysis, _ = inv_db
    unmatched_incident = create_incident(
        db,
        project_id=project.id,
        title="Unmatched trace",
        stack_trace="Error: Something failed with no repository frames",
    )

    raw = json.dumps(
        {
            "findings": [
                {
                    "category": "insufficient_evidence",
                    "explanation": "Stack trace contains no matching repository frames.",
                    "confidence": 0.2,
                    "suggested_fix": "Capture a fuller stack trace.",
                    "references": [],
                    "supporting_facts": ["No source frames matched"],
                    "limitations": ["Empty evidence context"],
                }
            ]
        }
    )

    updated = execute_investigation(
        db,
        incident_id=unmatched_incident.id,
        analysis_id=analysis.id,
        provider=StubAIProvider(raw),
    )
    assert updated.status == "completed"
    assert parse_and_validate_findings(raw, {})[0]["evidence"]["references"] == []
