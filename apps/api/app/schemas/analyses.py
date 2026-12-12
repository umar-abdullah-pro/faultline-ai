from datetime import datetime
import uuid
from pydantic import BaseModel


class AnalysisStartRequest(BaseModel):
    """Options for initiating repository static analysis."""

    include_call_graph: bool = True
    include_dependencies: bool = True


class AnalysisStartResponse(BaseModel):
    """Immediate 202 response for queued analysis."""

    analysis_id: uuid.UUID
    status: str


class AnalysisListItem(BaseModel):
    """Summary of an analysis run for a project."""

    id: uuid.UUID
    project_id: uuid.UUID
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None


class AnalysisListResponse(BaseModel):
    """List wrapper for project analyses."""

    items: list[AnalysisListItem]


class AnalysisStatistics(BaseModel):
    """Counts produced by repository analysis."""

    files_discovered: int
    files_parsed: int
    symbols_extracted: int
    dependencies_found: int


class AnalysisDiagnostics(BaseModel):
    """Non-fatal issues encountered during analysis."""

    failed_files: list[dict[str, str]] = []
    unresolved_imports: list[dict[str, str]] = []


class AnalysisDetailResponse(BaseModel):
    """Detailed analysis status and statistics."""

    id: uuid.UUID
    project_id: uuid.UUID
    status: str
    statistics: AnalysisStatistics | None = None
    diagnostics: AnalysisDiagnostics | None = None
    error_message: str | None = None


class GraphNode(BaseModel):
    """Node in the dependency or call graph."""

    id: str
    label: str
    type: str


class GraphEdge(BaseModel):
    """Directed edge in the dependency or call graph."""

    id: str
    source: str
    target: str
    type: str


class GraphMetadata(BaseModel):
    """Metadata describing graph semantics and reliability."""

    graph_type: str
    is_approximate: bool


class AnalysisGraphResponse(BaseModel):
    """API response for GET /analyses/{analysis_id}/graph."""

    nodes: list[GraphNode]
    edges: list[GraphEdge]
    metadata: GraphMetadata
