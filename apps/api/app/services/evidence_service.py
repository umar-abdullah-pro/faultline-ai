from dataclasses import dataclass, field
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Dependency, SourceFile, Symbol
from app.services.project_service import get_project_file_content, get_project_or_404
from app.services.stacktrace_service import ParsedStackFrame, parse_stack_trace

DEFAULT_SNIPPET_RADIUS = 15
DEFAULT_MAX_SNIPPETS = 8
NEIGHBOR_HEADER_LINES = 25


@dataclass(frozen=True)
class CodeSnippetEvidence:
    """Bounded source code snippet retrieved for a matched file or dependency."""

    file_id: uuid.UUID
    file_path: str
    start_line: int
    end_line: int
    content: str
    reason: str
    matched_frame_line: int | None = None
    enclosing_symbols: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RelatedModuleContext:
    """Direct module dependency relationship involving a matched source file."""

    source_file: str
    target_file: str
    relationship: str


@dataclass(frozen=True)
class IncidentEvidenceBundle:
    """Structured evidence package assembled from stack frames and static analysis."""

    error_message: str
    parsed_frames: list[ParsedStackFrame]
    matched_snippets: list[CodeSnippetEvidence]
    related_modules: list[RelatedModuleContext]
    unmatched_frames: list[dict[str, Any]]
    limitations: list[str]

    def to_prompt_dict(self) -> dict[str, Any]:
        """Serialize bundle into bounded JSON-safe context for Day 5 LLM prompts."""
        return {
            "error_message": self.error_message,
            "frames": [
                {
                    "function": f.function_name,
                    "file": f.file_path,
                    "line": f.line,
                    "column": f.column,
                    "is_internal": f.is_internal,
                    "is_dependency": f.is_dependency,
                }
                for f in self.parsed_frames
            ],
            "code_snippets": [
                {
                    "file_path": s.file_path,
                    "start_line": s.start_line,
                    "end_line": s.end_line,
                    "reason": s.reason,
                    "enclosing_symbols": s.enclosing_symbols,
                    "content": s.content,
                }
                for s in self.matched_snippets
            ],
            "related_modules": [
                {
                    "source_file": m.source_file,
                    "target_file": m.target_file,
                    "relationship": m.relationship,
                }
                for m in self.related_modules
            ],
            "unmatched_frames": self.unmatched_frames,
            "limitations": self.limitations,
        }


def match_frame_to_source_file(
    frame: ParsedStackFrame,
    source_files: list[SourceFile],
) -> SourceFile | None:
    """Match a normalized stack frame path to a project SourceFile."""
    if frame.is_internal or frame.is_dependency or not frame.normalized_path:
        return None

    target = frame.normalized_path.lower()

    # 1. Exact path match
    for sf in source_files:
        if sf.file_path.lower() == target:
            return sf

    # 2. Longest suffix match on '/' segment boundary (e.g. /app/src/pay.js -> src/pay.js)
    suffix_matches = [
        sf for sf in source_files if target.endswith("/" + sf.file_path.lower())
    ]
    if suffix_matches:
        return max(suffix_matches, key=lambda sf: len(sf.file_path))

    # 3. Reverse suffix match when trace has shorter relative path (e.g. pay.js -> src/pay.js)
    reverse_matches = [
        sf
        for sf in source_files
        if sf.file_path.lower().endswith("/" + target)
    ]
    if len(reverse_matches) == 1:
        return reverse_matches[0]

    return None


def _compute_snippet_bounds(
    target_line: int | None,
    total_lines: int,
    radius: int,
    file_path: str,
    limitations: list[str],
) -> tuple[int, int]:
    """Compute valid 1-based [start_line, end_line] window and record line anomalies."""
    if total_lines <= 0:
        return 1, 1

    if target_line is None:
        limitations.append(f"Stack frame for {file_path} did not include a line number.")
        return 1, min(total_lines, radius * 2)

    if target_line < 1 or target_line > total_lines:
        limitations.append(
            f"Stack frame line {target_line} for {file_path} is outside file bounds (1..{total_lines})."
        )
        clamped = min(max(1, target_line), total_lines)
        return max(1, clamped - radius), min(total_lines, clamped + radius)

    return max(1, target_line - radius), min(total_lines, target_line + radius)


def retrieve_incident_evidence(
    db: Session,
    project_id: uuid.UUID,
    stack_trace: str,
    analysis_id: uuid.UUID | None = None,
    snippet_radius: int = DEFAULT_SNIPPET_RADIUS,
    max_snippets: int = DEFAULT_MAX_SNIPPETS,
) -> IncidentEvidenceBundle:
    """Match stack trace frames to repository files, symbols, and dependency context."""
    get_project_or_404(db, project_id)
    parsed_trace = parse_stack_trace(stack_trace)

    source_files = list(
        db.scalars(
            select(SourceFile)
            .where(SourceFile.project_id == project_id)
            .order_by(SourceFile.file_path.asc())
        ).all()
    )
    files_by_id = {sf.id: sf for sf in source_files}

    symbols_by_file: dict[uuid.UUID, list[Symbol]] = {}
    if analysis_id is not None:
        for sym in db.scalars(
            select(Symbol)
            .where(Symbol.analysis_id == analysis_id)
            .order_by(Symbol.start_line.asc())
        ).all():
            symbols_by_file.setdefault(sym.file_id, []).append(sym)

    matched_snippets: list[CodeSnippetEvidence] = []
    unmatched_frames: list[dict[str, Any]] = []
    limitations: list[str] = []
    matched_file_ids: list[uuid.UUID] = []
    seen_ranges: set[tuple[uuid.UUID, int, int]] = set()

    if not parsed_trace.frames:
        limitations.append("No parseable stack frames were found in the submitted stack trace.")

    for frame in parsed_trace.frames:
        if frame.is_internal or frame.is_dependency:
            continue

        matched_file = match_frame_to_source_file(frame, source_files)
        if matched_file is None:
            unmatched_frames.append(
                {
                    "file_path": frame.file_path or "",
                    "function_name": frame.function_name,
                    "line": frame.line,
                    "reason": "File path did not match any uploaded repository source file.",
                }
            )
            continue

        if matched_file.id not in matched_file_ids:
            matched_file_ids.append(matched_file.id)

        if len(matched_snippets) >= max_snippets:
            continue

        s_line, e_line = _compute_snippet_bounds(
            target_line=frame.line,
            total_lines=matched_file.line_count,
            radius=snippet_radius,
            file_path=matched_file.file_path,
            limitations=limitations,
        )

        range_key = (matched_file.id, s_line, e_line)
        if range_key in seen_ranges:
            continue
        seen_ranges.add(range_key)

        try:
            _, actual_s, actual_e, content = get_project_file_content(
                db,
                project_id=project_id,
                file_id=matched_file.id,
                start_line=s_line,
                end_line=e_line,
            )
        except Exception:
            limitations.append(
                f"Source content for {matched_file.file_path} could not be read from disk."
            )
            continue

        enclosing = []
        if frame.line is not None:
            enclosing = [
                f"{sym.symbol_type} {sym.name} ({sym.start_line}-{sym.end_line})"
                for sym in symbols_by_file.get(matched_file.id, [])
                if sym.start_line <= frame.line <= sym.end_line
            ]

        fn_label = f" ({frame.function_name})" if frame.function_name else ""
        matched_snippets.append(
            CodeSnippetEvidence(
                file_id=matched_file.id,
                file_path=matched_file.file_path,
                start_line=actual_s,
                end_line=actual_e,
                content=content,
                reason=f"Matched stack frame{fn_label}",
                matched_frame_line=frame.line,
                enclosing_symbols=enclosing,
            )
        )

    related_modules: list[RelatedModuleContext] = []
    neighbor_file_ids: list[uuid.UUID] = []

    if analysis_id is not None and matched_file_ids:
        deps = list(
            db.scalars(
                select(Dependency).where(
                    Dependency.analysis_id == analysis_id,
                    Dependency.relationship_type == "imports",
                )
            ).all()
        )
        matched_set = set(matched_file_ids)
        seen_rel: set[tuple[str, str, str]] = set()

        for dep in deps:
            if dep.source_file_id in matched_set or dep.target_file_id in matched_set:
                src_sf = files_by_id.get(dep.source_file_id)
                dst_sf = files_by_id.get(dep.target_file_id)
                if src_sf and dst_sf:
                    rel_key = (src_sf.file_path, dst_sf.file_path, dep.relationship_type)
                    if rel_key not in seen_rel:
                        seen_rel.add(rel_key)
                        related_modules.append(
                            RelatedModuleContext(
                                source_file=src_sf.file_path,
                                target_file=dst_sf.file_path,
                                relationship=dep.relationship_type,
                            )
                        )
                    for candidate_id in (dep.source_file_id, dep.target_file_id):
                        if (
                            candidate_id not in matched_set
                            and candidate_id not in neighbor_file_ids
                        ):
                            neighbor_file_ids.append(candidate_id)

        for neighbor_id in neighbor_file_ids:
            if len(matched_snippets) >= max_snippets:
                break
            neighbor = files_by_id.get(neighbor_id)
            if neighbor is None or neighbor.line_count <= 0:
                continue
            try:
                _, actual_s, actual_e, content = get_project_file_content(
                    db,
                    project_id=project_id,
                    file_id=neighbor.id,
                    start_line=1,
                    end_line=min(neighbor.line_count, NEIGHBOR_HEADER_LINES),
                )
            except Exception:
                continue
            matched_snippets.append(
                CodeSnippetEvidence(
                    file_id=neighbor.id,
                    file_path=neighbor.file_path,
                    start_line=actual_s,
                    end_line=actual_e,
                    content=content,
                    reason="Direct module dependency of matched stack frame file",
                )
            )

    if not matched_snippets:
        limitations.append("No repository source files matched the submitted stack trace.")

    return IncidentEvidenceBundle(
        error_message=parsed_trace.error_message,
        parsed_frames=parsed_trace.frames,
        matched_snippets=matched_snippets,
        related_modules=related_modules,
        unmatched_frames=unmatched_frames,
        limitations=limitations,
    )
