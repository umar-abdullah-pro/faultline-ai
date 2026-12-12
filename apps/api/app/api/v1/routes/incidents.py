import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.incidents import (
    EvidenceReference,
    FindingEvidence,
    FindingItem,
    IncidentCreateRequest,
    IncidentCreateResponse,
    IncidentDetailResponse,
    IncidentFindingsResponse,
    IncidentListItem,
    IncidentListResponse,
    InvestigateRequest,
    InvestigateStartResponse,
)
from app.services.incident_service import (
    create_incident,
    get_incident_or_404,
    list_project_incidents,
)
from app.services.investigation_service import (
    list_incident_findings,
    run_investigation_task,
    start_investigation_job,
)

router = APIRouter(tags=["incidents"])


@router.post(
    "/projects/{project_id}/incidents",
    response_model=IncidentCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_incident(
    project_id: uuid.UUID,
    payload: IncidentCreateRequest,
    db: Session = Depends(get_db),
) -> IncidentCreateResponse:
    """Create a new incident for an uploaded project."""
    incident = create_incident(
        db,
        project_id=project_id,
        title=payload.title,
        stack_trace=payload.stack_trace,
    )
    return IncidentCreateResponse(
        id=incident.id,
        project_id=incident.project_id,
        title=incident.title,
        status=incident.status,
    )


@router.get("/projects/{project_id}/incidents", response_model=IncidentListResponse)
def get_project_incidents(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> IncidentListResponse:
    """List incidents belonging to a project, newest first."""
    incidents = list_project_incidents(db, project_id)
    return IncidentListResponse(
        items=[
            IncidentListItem(
                id=inc.id,
                project_id=inc.project_id,
                analysis_id=inc.analysis_id,
                title=inc.title,
                status=inc.status,
                created_at=inc.created_at,
            )
            for inc in incidents
        ]
    )


@router.get("/incidents/{incident_id}", response_model=IncidentDetailResponse)
def get_incident(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> IncidentDetailResponse:
    """Retrieve incident details."""
    incident = get_incident_or_404(db, incident_id)
    return IncidentDetailResponse(
        id=incident.id,
        project_id=incident.project_id,
        analysis_id=incident.analysis_id,
        title=incident.title,
        stack_trace=incident.stack_trace,
        status=incident.status,
        created_at=incident.created_at,
    )


@router.post(
    "/incidents/{incident_id}/investigate",
    response_model=InvestigateStartResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def investigate_incident(
    incident_id: uuid.UUID,
    payload: InvestigateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> InvestigateStartResponse:
    """Queue AI investigation for an incident against a completed analysis."""
    incident = start_investigation_job(
        db,
        incident_id=incident_id,
        analysis_id=payload.analysis_id,
    )
    background_tasks.add_task(
        run_investigation_task,
        incident.id,
        payload.analysis_id,
    )
    return InvestigateStartResponse(
        incident_id=incident.id,
        status=incident.status,
    )


@router.get("/incidents/{incident_id}/findings", response_model=IncidentFindingsResponse)
def get_incident_findings(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> IncidentFindingsResponse:
    """Retrieve investigation status and ranked findings."""
    incident, findings = list_incident_findings(db, incident_id)
    return IncidentFindingsResponse(
        incident_id=incident.id,
        status=incident.status,
        findings=[
            FindingItem(
                id=f.id,
                file_id=f.file_id,
                rank=f.rank,
                category=f.category,
                explanation=f.explanation,
                confidence=f.confidence,
                evidence=FindingEvidence(
                    references=[
                        EvidenceReference(**ref)
                        for ref in (f.evidence or {}).get("references", [])
                    ],
                    supporting_facts=(f.evidence or {}).get("supporting_facts", []),
                    limitations=(f.evidence or {}).get("limitations", []),
                ),
                suggested_fix=f.suggested_fix,
            )
            for f in findings
        ],
    )
