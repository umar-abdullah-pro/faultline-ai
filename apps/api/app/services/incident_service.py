import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ApiError
from app.models import Incident
from app.services.project_service import get_project_or_404


def create_incident(
    db: Session,
    project_id: uuid.UUID,
    title: str,
    stack_trace: str,
) -> Incident:
    """Validate and persist a new incident for a project."""
    project = get_project_or_404(db, project_id)

    clean_title = title.strip()
    clean_trace = stack_trace.strip()
    if not clean_title:
        raise ApiError(422, "INVALID_REQUEST", "Incident title must not be empty.")
    if not clean_trace:
        raise ApiError(422, "INVALID_REQUEST", "Stack trace must not be empty.")

    incident = Incident(
        project_id=project.id,
        title=clean_title[:255],
        stack_trace=clean_trace,
        status="submitted",
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


def list_project_incidents(db: Session, project_id: uuid.UUID) -> list[Incident]:
    """Return incidents for a project ordered newest first."""
    get_project_or_404(db, project_id)
    stmt = (
        select(Incident)
        .where(Incident.project_id == project_id)
        .order_by(Incident.created_at.desc())
    )
    return list(db.scalars(stmt).all())


def get_incident_or_404(db: Session, incident_id: uuid.UUID) -> Incident:
    """Fetch an incident by ID or raise 404 INCIDENT_NOT_FOUND."""
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise ApiError(404, "INCIDENT_NOT_FOUND", "The requested incident does not exist.")
    return incident
