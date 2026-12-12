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
