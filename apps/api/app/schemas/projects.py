from datetime import datetime
import uuid
from pydantic import BaseModel


class ProjectCreateResponse(BaseModel):
    """Response returned after creating a project from a ZIP archive."""

    id: uuid.UUID
    name: str
    language: str
    status: str = "uploaded"


class ProjectItem(BaseModel):
    """Summary representation of a project."""

    id: uuid.UUID
    name: str
    language: str
    created_at: datetime


class ProjectListResponse(BaseModel):
    """Paginated/list wrapper for projects."""

    items: list[ProjectItem]


class FileContentResponse(BaseModel):
    """Bounded source file snippet for authorized project paths."""

    file_id: uuid.UUID
    file_path: str
    start_line: int
    end_line: int
    content: str
