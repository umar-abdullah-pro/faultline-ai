from pathlib import Path
import shutil
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ApiError
from app.models import Project, SourceFile
from app.services.archive_service import extract_repository_zip


def get_project_storage_path(root_path: str) -> Path:
    """Resolve and verify a project's directory inside the controlled storage root."""
    storage_root = settings.resolved_storage_dir
    storage_root.mkdir(parents=True, exist_ok=True)
    candidate = (storage_root / root_path).resolve()
    if not candidate.is_relative_to(storage_root):
        raise ApiError(500, "INVALID_REQUEST", "Invalid project storage path.")
    return candidate


def create_project_from_zip(
    db: Session,
    name: str,
    archive_bytes: bytes,
) -> Project:
    """Create a project, safely extract its archive, and persist source file metadata."""
    clean_name = name.strip()
    if not clean_name:
        raise ApiError(422, "INVALID_REQUEST", "Project name must not be empty.")

    project_id = uuid.uuid4()
    rel_root = str(project_id)
    project_dir = get_project_storage_path(rel_root)

    try:
        extracted_files, language = extract_repository_zip(
            archive_bytes=archive_bytes,
            dest_dir=project_dir,
            max_upload_bytes=settings.max_upload_size_mb * 1024 * 1024,
            max_extracted_bytes=settings.max_extracted_size_mb * 1024 * 1024,
            max_entries=settings.max_archive_entries,
        )

        project = Project(
            id=project_id,
            name=clean_name,
            root_path=rel_root,
            language=language,
        )
        db.add(project)
        db.flush()

        for item in extracted_files:
            db.add(
                SourceFile(
                    project_id=project.id,
                    file_path=item.file_path,
                    content_hash=item.content_hash,
                    line_count=item.line_count,
                )
            )

        db.commit()
        db.refresh(project)
        return project
    except Exception:
        db.rollback()
        shutil.rmtree(project_dir, ignore_errors=True)
        raise


def list_projects(db: Session) -> list[Project]:
    """Return all projects ordered by newest first."""
    stmt = select(Project).order_by(Project.created_at.desc())
    return list(db.scalars(stmt).all())


def get_project_or_404(db: Session, project_id: uuid.UUID) -> Project:
    """Fetch a project by ID or raise 404 PROJECT_NOT_FOUND."""
    project = db.get(Project, project_id)
    if project is None:
        raise ApiError(404, "PROJECT_NOT_FOUND", "The requested project does not exist.")
    return project


def get_project_file_content(
    db: Session,
    project_id: uuid.UUID,
    file_id: uuid.UUID,
    start_line: int | None = None,
    end_line: int | None = None,
) -> tuple[SourceFile, int, int, str]:
    """Return bounded file content for an authorized SourceFile inside the project."""
    project = get_project_or_404(db, project_id)
    source_file = db.get(SourceFile, file_id)
    if source_file is None or source_file.project_id != project.id:
        raise ApiError(404, "INVALID_REQUEST", "Source file not found for this project.")

    project_dir = get_project_storage_path(project.root_path)
    target = (project_dir / source_file.file_path).resolve()
    if not target.is_relative_to(project_dir) or not target.is_file():
        raise ApiError(404, "INVALID_REQUEST", "Source file content is unavailable on disk.")

    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    total = len(lines)
    if total == 0:
        return source_file, 1, 1, ""

    s_line = max(1, start_line) if start_line is not None else 1
    e_line = min(total, end_line) if end_line is not None else total
    if s_line > e_line:
        raise ApiError(422, "INVALID_REQUEST", "start_line must not exceed end_line.")

    snippet = "\n".join(lines[s_line - 1 : e_line])
    return source_file, s_line, e_line, snippet


def delete_project(db: Session, project_id: uuid.UUID) -> None:
    """Delete a project, cascading DB rows and removing controlled local storage."""
    project = get_project_or_404(db, project_id)
    project_dir = get_project_storage_path(project.root_path)
    db.delete(project)
    db.commit()
    shutil.rmtree(project_dir, ignore_errors=True)
