import uuid

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ApiError
from app.db.session import get_db
from app.schemas.projects import (
    FileContentResponse,
    ProjectCreateResponse,
    ProjectItem,
    ProjectListResponse,
)
from app.services.project_service import (
    create_project_from_zip,
    delete_project,
    get_project_file_content,
    get_project_or_404,
    list_projects,
)

router = APIRouter(prefix="/projects", tags=["projects"])

UPLOAD_CHUNK_SIZE = 1024 * 1024


async def _read_bounded_upload(upload: UploadFile, max_bytes: int) -> bytes:
    """Read an uploaded file in chunks while enforcing the maximum byte limit."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(UPLOAD_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ApiError(
                413,
                "ARCHIVE_TOO_LARGE",
                f"Archive exceeds maximum upload size of {settings.max_upload_size_mb} MB.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post(
    "",
    response_model=ProjectCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    name: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ProjectCreateResponse:
    """Create a project from a repository ZIP upload."""
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    archive_bytes = await _read_bounded_upload(file, max_bytes)
    project = create_project_from_zip(db, name=name, archive_bytes=archive_bytes)
    return ProjectCreateResponse(
        id=project.id,
        name=project.name,
        language=project.language,
        status="uploaded",
    )


@router.get("", response_model=ProjectListResponse)
def get_projects(db: Session = Depends(get_db)) -> ProjectListResponse:
    """List uploaded projects."""
    projects = list_projects(db)
    return ProjectListResponse(
        items=[
            ProjectItem(
                id=p.id,
                name=p.name,
                language=p.language,
                created_at=p.created_at,
            )
            for p in projects
        ]
    )


@router.get("/{project_id}", response_model=ProjectItem)
def get_project(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ProjectItem:
    """Retrieve project metadata."""
    project = get_project_or_404(db, project_id)
    return ProjectItem(
        id=project.id,
        name=project.name,
        language=project.language,
        created_at=project.created_at,
    )


@router.get("/{project_id}/files/{file_id}/content", response_model=FileContentResponse)
def get_file_content(
    project_id: uuid.UUID,
    file_id: uuid.UUID,
    start_line: int | None = Query(default=None, ge=1),
    end_line: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
) -> FileContentResponse:
    """Retrieve bounded source code lines for a file in the project."""
    source_file, s_line, e_line, content = get_project_file_content(
        db,
        project_id=project_id,
        file_id=file_id,
        start_line=start_line,
        end_line=end_line,
    )
    return FileContentResponse(
        file_id=source_file.id,
        file_path=source_file.file_path,
        start_line=s_line,
        end_line=e_line,
        content=content,
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_project(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a project, its DB records, and its controlled local directory."""
    delete_project(db, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
