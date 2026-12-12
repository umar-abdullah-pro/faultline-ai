from datetime import datetime
import uuid
from pydantic import BaseModel


class IncidentCreateRequest(BaseModel):
    """Request payload for creating an incident."""

    title: str
    stack_trace: str


class IncidentCreateResponse(BaseModel):
    """201 response after submitting an incident."""

    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    status: str


class IncidentListItem(BaseModel):
    """Summary representation of an incident."""

    id: uuid.UUID
    project_id: uuid.UUID
    analysis_id: uuid.UUID | None = None
    title: str
    status: str
    created_at: datetime


class IncidentListResponse(BaseModel):
    """List wrapper for project incidents."""

    items: list[IncidentListItem]


class IncidentDetailResponse(BaseModel):
    """Detailed incident record."""

    id: uuid.UUID
    project_id: uuid.UUID
    analysis_id: uuid.UUID | None = None
    title: str
    stack_trace: str
    status: str
    created_at: datetime


class InvestigateRequest(BaseModel):
    """Request body for POST /incidents/{incident_id}/investigate."""

    analysis_id: uuid.UUID


class InvestigateStartResponse(BaseModel):
    """202 response when investigation begins."""

    incident_id: uuid.UUID
    status: str


class EvidenceReference(BaseModel):
    """Source code location cited by a finding."""

    file_path: str
    start_line: int
    end_line: int
    reason: str | None = None


class FindingEvidence(BaseModel):
    """Structured evidence attached to a finding."""

    references: list[EvidenceReference]
    supporting_facts: list[str]
    limitations: list[str]


class FindingItem(BaseModel):
    """Single ranked investigation finding."""

    id: uuid.UUID
    file_id: uuid.UUID | None = None
    rank: int
    category: str
    explanation: str
    confidence: float | None = None
    evidence: FindingEvidence
    suggested_fix: str | None = None


class IncidentFindingsResponse(BaseModel):
    """Response for GET /incidents/{incident_id}/findings."""

    incident_id: uuid.UUID
    status: str
    findings: list[FindingItem]
