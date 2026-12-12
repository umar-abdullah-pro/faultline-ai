from datetime import datetime, timezone
from pathlib import Path
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ApiError
from app.db.session import SessionLocal
from app.models import Analysis, Dependency, Project, SourceFile, Symbol
from app.services.graph_service import build_and_persist_dependencies
from app.services.parser_service import ParsedCall, ParsedImport, parse_source_code
from app.services.project_service import get_project_or_404


def create_analysis_job(db: Session, project_id: uuid.UUID) -> Analysis:
    """Create a pending analysis record for a project."""
    project = get_project_or_404(db, project_id)
    analysis = Analysis(
        project_id=project.id,
        status="pending",
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


def run_analysis_task(
    analysis_id: uuid.UUID,
    include_dependencies: bool = True,
    include_call_graph: bool = True,
) -> None:
    """Execute repository parsing in a background task with its own DB session."""
    db = SessionLocal()
    try:
        execute_analysis(
            db,
            analysis_id,
            include_dependencies=include_dependencies,
            include_call_graph=include_call_graph,
        )
    finally:
        db.close()


def execute_analysis(
    db: Session,
    analysis_id: uuid.UUID,
    include_dependencies: bool = True,
    include_call_graph: bool = True,
) -> Analysis:
    """Parse all project source files and persist extracted symbols and diagnostics."""
    analysis = db.get(Analysis, analysis_id)
    if analysis is None:
        raise ApiError(404, "ANALYSIS_NOT_FOUND", "The requested analysis does not exist.")

    analysis.status = "running"
    analysis.started_at = datetime.now(timezone.utc)
    analysis.error_message = None
    db.commit()

    try:
        project = db.get(Project, analysis.project_id)
        if project is None:
            raise RuntimeError("Associated project was not found.")

        storage_root = settings.resolved_storage_dir
        project_dir = (storage_root / project.root_path).resolve()
        if not project_dir.is_relative_to(storage_root) or not project_dir.is_dir():
            raise RuntimeError("Project storage directory is missing or invalid.")

        source_files = list(
            db.scalars(
                select(SourceFile)
                .where(SourceFile.project_id == project.id)
                .order_by(SourceFile.file_path.asc())
            ).all()
        )

        failed_files: list[dict[str, str]] = []
        parsed_imports_by_file: dict[uuid.UUID, list[ParsedImport]] = {}
        parsed_calls_by_file: dict[uuid.UUID, list[ParsedCall]] = {}
        symbols_by_file: dict[uuid.UUID, list[Symbol]] = {}
        files_parsed = 0

        for src_file in source_files:
            file_path_on_disk = (project_dir / src_file.file_path).resolve()
            if not file_path_on_disk.is_relative_to(project_dir) or not file_path_on_disk.is_file():
                failed_files.append(
                    {"file_path": src_file.file_path, "reason": "Source file missing on disk."}
                )
                continue

            try:
                content = file_path_on_disk.read_text(encoding="utf-8", errors="replace")
                parsed = parse_source_code(src_file.file_path, content)
            except Exception as exc:
                failed_files.append({"file_path": src_file.file_path, "reason": str(exc)})
                continue

            if parsed.has_syntax_error:
                failed_files.append(
                    {
                        "file_path": src_file.file_path,
                        "reason": "Syntax errors detected; partial symbols extracted.",
                    }
                )
            else:
                files_parsed += 1

            file_symbol_models: list[Symbol] = []
            for sym in parsed.symbols:
                sym_model = Symbol(
                    id=uuid.uuid4(),
                    analysis_id=analysis.id,
                    file_id=src_file.id,
                    name=sym.name[:500],
                    symbol_type=sym.symbol_type,
                    start_line=sym.start_line,
                    end_line=sym.end_line,
                )
                db.add(sym_model)
                file_symbol_models.append(sym_model)

            symbols_by_file[src_file.id] = file_symbol_models
            parsed_imports_by_file[src_file.id] = parsed.imports
            parsed_calls_by_file[src_file.id] = parsed.calls

        db.flush()

        unresolved_imports = build_and_persist_dependencies(
            db=db,
            analysis=analysis,
            source_files=source_files,
            parsed_imports_by_file=parsed_imports_by_file,
            parsed_calls_by_file=parsed_calls_by_file,
            symbols_by_file=symbols_by_file,
            include_dependencies=include_dependencies,
            include_call_graph=include_call_graph,
        )

        analysis.diagnostics = {
            "files_discovered": len(source_files),
            "files_parsed": files_parsed,
            "failed_files": failed_files,
            "unresolved_imports": unresolved_imports,
        }
        analysis.status = "completed"
        analysis.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(analysis)
        return analysis
    except Exception as exc:
        db.rollback()
        failed_analysis = db.get(Analysis, analysis_id)
        if failed_analysis is not None:
            failed_analysis.status = "failed"
            failed_analysis.completed_at = datetime.now(timezone.utc)
            failed_analysis.error_message = str(exc)
            db.commit()
            db.refresh(failed_analysis)
            return failed_analysis
        raise


def list_project_analyses(db: Session, project_id: uuid.UUID) -> list[Analysis]:
    """List analyses belonging to a project, newest first."""
    get_project_or_404(db, project_id)
    stmt = (
        select(Analysis)
        .where(Analysis.project_id == project_id)
        .order_by(Analysis.started_at.desc().nullslast())
    )
    return list(db.scalars(stmt).all())


def get_analysis_or_404(db: Session, analysis_id: uuid.UUID) -> Analysis:
    """Fetch an analysis or raise 404 ANALYSIS_NOT_FOUND."""
    analysis = db.get(Analysis, analysis_id)
    if analysis is None:
        raise ApiError(404, "ANALYSIS_NOT_FOUND", "The requested analysis does not exist.")
    return analysis


def get_analysis_statistics(db: Session, analysis: Analysis) -> dict[str, int]:
    """Compute statistics for an analysis record."""
    files_discovered = db.scalar(
        select(func.count(SourceFile.id)).where(SourceFile.project_id == analysis.project_id)
    ) or 0
    symbols_extracted = db.scalar(
        select(func.count(Symbol.id)).where(Symbol.analysis_id == analysis.id)
    ) or 0
    dependencies_found = db.scalar(
        select(func.count(Dependency.id)).where(
            Dependency.analysis_id == analysis.id,
            Dependency.relationship_type == "imports",
        )
    ) or 0

    diagnostics = analysis.diagnostics or {}
    files_parsed = int(diagnostics.get("files_parsed", 0))

    return {
        "files_discovered": int(files_discovered),
        "files_parsed": files_parsed,
        "symbols_extracted": int(symbols_extracted),
        "dependencies_found": int(dependencies_found),
    }
