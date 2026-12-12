import uuid

from fastapi import APIRouter, BackgroundTasks, Body, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.analyses import (
    AnalysisDetailResponse,
    AnalysisDiagnostics,
    AnalysisGraphResponse,
    AnalysisListItem,
    AnalysisListResponse,
    AnalysisStartRequest,
    AnalysisStartResponse,
    AnalysisStatistics,
)
from app.services.analysis_service import (
    create_analysis_job,
    get_analysis_or_404,
    get_analysis_statistics,
    list_project_analyses,
    run_analysis_task,
)
from app.services.graph_service import get_analysis_graph

router = APIRouter(tags=["analyses"])


@router.post(
    "/projects/{project_id}/analyze",
    response_model=AnalysisStartResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def start_analysis(
    project_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    options: AnalysisStartRequest | None = Body(default=None),
    db: Session = Depends(get_db),
) -> AnalysisStartResponse:
    """Queue repository static analysis in a background task."""
    opts = options or AnalysisStartRequest()
    analysis = create_analysis_job(db, project_id)
    background_tasks.add_task(
        run_analysis_task,
        analysis.id,
        opts.include_dependencies,
        opts.include_call_graph,
    )
    return AnalysisStartResponse(
        analysis_id=analysis.id,
        status=analysis.status,
    )


@router.get("/projects/{project_id}/analyses", response_model=AnalysisListResponse)
def get_project_analyses(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> AnalysisListResponse:
    """List analyses for a project, most recent first."""
    analyses = list_project_analyses(db, project_id)
    return AnalysisListResponse(
        items=[
            AnalysisListItem(
                id=a.id,
                project_id=a.project_id,
                status=a.status,
                started_at=a.started_at,
                completed_at=a.completed_at,
                error_message=a.error_message,
            )
            for a in analyses
        ]
    )


@router.get("/analyses/{analysis_id}", response_model=AnalysisDetailResponse)
def get_analysis_status(
    analysis_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> AnalysisDetailResponse:
    """Retrieve analysis job status, statistics, and diagnostics."""
    analysis = get_analysis_or_404(db, analysis_id)

    stats = None
    diagnostics = None
    if analysis.status == "completed":
        raw_stats = get_analysis_statistics(db, analysis)
        stats = AnalysisStatistics(**raw_stats)
        raw_diag = analysis.diagnostics or {}
        diagnostics = AnalysisDiagnostics(
            failed_files=raw_diag.get("failed_files", []),
            unresolved_imports=raw_diag.get("unresolved_imports", []),
        )

    return AnalysisDetailResponse(
        id=analysis.id,
        project_id=analysis.project_id,
        status=analysis.status,
        statistics=stats,
        diagnostics=diagnostics,
        error_message=analysis.error_message,
    )


@router.get("/analyses/{analysis_id}/graph", response_model=AnalysisGraphResponse)
def get_graph(
    analysis_id: uuid.UUID,
    graph_type: str = Query(default="module_dependency"),
    db: Session = Depends(get_db),
) -> AnalysisGraphResponse:
    """Retrieve the module dependency or approximate function-call graph."""
    return get_analysis_graph(db, analysis_id, graph_type=graph_type)
