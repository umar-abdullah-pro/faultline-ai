from pathlib import PurePosixPath
import uuid

import networkx as nx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ApiError
from app.models import Analysis, Dependency, SourceFile, Symbol
from app.schemas.analyses import (
    AnalysisGraphResponse,
    GraphEdge,
    GraphMetadata,
    GraphNode,
)
from app.services.parser_service import ParsedCall, ParsedImport

RESOLVE_EXTENSIONS = (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts")
JS_TO_TS_FALLBACKS = {
    ".js": (".ts", ".tsx"),
    ".jsx": (".tsx", ".ts"),
    ".mjs": (".mts",),
    ".cjs": (".cts",),
}


def _normalize_posix_join(base_dir: str, rel_specifier: str) -> str | None:
    """Resolve a relative specifier against base_dir without escaping project root."""
    stack = [seg for seg in base_dir.split("/") if seg]
    for part in rel_specifier.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not stack:
                return None
            stack.pop()
        else:
            stack.append(part)
    return "/".join(stack)


def resolve_relative_import(
    source_file_path: str,
    specifier: str,
    known_paths: set[str],
) -> str | None:
    """Resolve a relative JS/TS import specifier to a known project file path."""
    cleaned = specifier.split("?", 1)[0].split("#", 1)[0].strip()
    if not (cleaned.startswith("./") or cleaned.startswith("../") or cleaned in {".", ".."}):
        return None

    parent_dir = PurePosixPath(source_file_path).parent.as_posix()
    if parent_dir == ".":
        parent_dir = ""

    resolved = _normalize_posix_join(parent_dir, cleaned)
    if resolved is None or not resolved:
        # Handle "." or ".." landing at root directory -> check root/index.*
        if resolved == "":
            for ext in RESOLVE_EXTENSIONS:
                candidate = f"index{ext}"
                if candidate in known_paths:
                    return candidate
        return None

    candidates: list[str] = [resolved]
    suffix = PurePosixPath(resolved).suffix.lower()

    if not suffix:
        for ext in RESOLVE_EXTENSIONS:
            candidates.append(f"{resolved}{ext}")
        for ext in RESOLVE_EXTENSIONS:
            candidates.append(f"{resolved}/index{ext}")
    else:
        for ts_ext in JS_TO_TS_FALLBACKS.get(suffix, ()):
            candidates.append(f"{resolved[:-len(suffix)]}{ts_ext}")

    for candidate in candidates:
        if candidate in known_paths:
            return candidate
    return None


def build_and_persist_dependencies(
    db: Session,
    analysis: Analysis,
    source_files: list[SourceFile],
    parsed_imports_by_file: dict[uuid.UUID, list[ParsedImport]],
    parsed_calls_by_file: dict[uuid.UUID, list[ParsedCall]],
    symbols_by_file: dict[uuid.UUID, list[Symbol]],
    include_dependencies: bool = True,
    include_call_graph: bool = True,
) -> list[dict[str, str]]:
    """Construct NetworkX dependency graph, persist edges, and return unresolved imports."""
    path_to_file = {sf.file_path: sf for sf in source_files}
    known_paths = set(path_to_file.keys())
    unresolved_imports: list[dict[str, str]] = []

    module_graph = nx.DiGraph()
    for sf in source_files:
        module_graph.add_node(sf.id, label=sf.file_path)

    resolved_targets_by_file: dict[uuid.UUID, set[uuid.UUID]] = {sf.id: set() for sf in source_files}
    seen_file_edges: set[tuple[uuid.UUID, uuid.UUID]] = set()

    for sf in source_files:
        for imp in parsed_imports_by_file.get(sf.id, []):
            target_path = resolve_relative_import(sf.file_path, imp.specifier, known_paths)
            if target_path is None:
                reason = (
                    "External or non-relative module"
                    if not imp.specifier.startswith((".", "/"))
                    else "Target module not found in repository"
                )
                unresolved_imports.append(
                    {
                        "source_file": sf.file_path,
                        "specifier": imp.specifier,
                        "line": str(imp.line),
                        "reason": reason,
                    }
                )
                continue

            target_file = path_to_file[target_path]
            if target_file.id == sf.id:
                continue

            resolved_targets_by_file[sf.id].add(target_file.id)
            edge_key = (sf.id, target_file.id)
            if edge_key not in seen_file_edges:
                seen_file_edges.add(edge_key)
                module_graph.add_edge(sf.id, target_file.id)

    if include_dependencies:
        for src_id, dst_id in sorted(seen_file_edges, key=lambda pair: (str(pair[0]), str(pair[1]))):
            db.add(
                Dependency(
                    analysis_id=analysis.id,
                    source_file_id=src_id,
                    target_file_id=dst_id,
                    relationship_type="imports",
                )
            )

    if include_call_graph:
        _persist_approximate_call_edges(
            db=db,
            analysis=analysis,
            source_files=source_files,
            parsed_calls_by_file=parsed_calls_by_file,
            symbols_by_file=symbols_by_file,
            resolved_targets_by_file=resolved_targets_by_file,
        )

    return unresolved_imports


def _persist_approximate_call_edges(
    db: Session,
    analysis: Analysis,
    source_files: list[SourceFile],
    parsed_calls_by_file: dict[uuid.UUID, list[ParsedCall]],
    symbols_by_file: dict[uuid.UUID, list[Symbol]],
    resolved_targets_by_file: dict[uuid.UUID, set[uuid.UUID]],
) -> None:
    """Resolve approximate static call edges between symbols within a file or its imports."""
    seen_symbol_edges: set[tuple[uuid.UUID, uuid.UUID]] = set()

    for sf in source_files:
        local_symbols = symbols_by_file.get(sf.id, [])
        caller_lookup = {
            sym.name: sym for sym in local_symbols if sym.symbol_type != "class"
        }

        candidate_files = [sf.id, *sorted(resolved_targets_by_file.get(sf.id, set()), key=str)]
        callee_candidates: dict[str, list[Symbol]] = {}
        for fid in candidate_files:
            for sym in symbols_by_file.get(fid, []):
                if sym.symbol_type == "class":
                    continue
                short_name = sym.name.split(".")[-1]
                callee_candidates.setdefault(sym.name, []).append(sym)
                if short_name != sym.name:
                    callee_candidates.setdefault(short_name, []).append(sym)

        for call in parsed_calls_by_file.get(sf.id, []):
            caller_sym = caller_lookup.get(call.caller_name)
            matches = callee_candidates.get(call.callee_name, [])
            if caller_sym is None or not matches:
                continue

            target_sym = matches[0]
            if caller_sym.id == target_sym.id:
                continue

            edge_key = (caller_sym.id, target_sym.id)
            if edge_key not in seen_symbol_edges:
                seen_symbol_edges.add(edge_key)
                db.add(
                    Dependency(
                        analysis_id=analysis.id,
                        source_file_id=caller_sym.file_id,
                        target_file_id=target_sym.file_id,
                        source_symbol_id=caller_sym.id,
                        target_symbol_id=target_sym.id,
                        relationship_type="calls",
                    )
                )


def get_analysis_graph(
    db: Session,
    analysis_id: uuid.UUID,
    graph_type: str = "module_dependency",
) -> AnalysisGraphResponse:
    """Build and return the requested NetworkX graph response for an analysis."""
    if graph_type not in {"module_dependency", "function_call"}:
        raise ApiError(
            422,
            "INVALID_REQUEST",
            "graph_type must be 'module_dependency' or 'function_call'.",
        )

    analysis = db.get(Analysis, analysis_id)
    if analysis is None:
        raise ApiError(404, "ANALYSIS_NOT_FOUND", "The requested analysis does not exist.")

    if analysis.status != "completed":
        raise ApiError(
            409,
            "ANALYSIS_NOT_COMPLETED",
            "Analysis must be completed before retrieving its dependency graph.",
        )

    if graph_type == "function_call":
        return _build_function_call_graph_response(db, analysis)
    return _build_module_graph_response(db, analysis)


def _build_module_graph_response(db: Session, analysis: Analysis) -> AnalysisGraphResponse:
    """Build deterministic module_dependency graph payload via NetworkX."""
    source_files = list(
        db.scalars(
            select(SourceFile)
            .where(SourceFile.project_id == analysis.project_id)
            .order_by(SourceFile.file_path.asc())
        ).all()
    )
    deps = list(
        db.scalars(
            select(Dependency).where(
                Dependency.analysis_id == analysis.id,
                Dependency.relationship_type == "imports",
            )
        ).all()
    )

    graph = nx.DiGraph()
    for sf in source_files:
        graph.add_node(str(sf.id), label=sf.file_path, type="file")

    for dep in deps:
        src = str(dep.source_file_id)
        dst = str(dep.target_file_id)
        if src in graph and dst in graph:
            graph.add_edge(src, dst, type="imports")

    nodes = [
        GraphNode(id=node_id, label=attrs["label"], type=attrs["type"])
        for node_id, attrs in graph.nodes(data=True)
    ]
    edges = [
        GraphEdge(
            id=f"edge-{idx}",
            source=src,
            target=dst,
            type=attrs["type"],
        )
        for idx, (src, dst, attrs) in enumerate(
            sorted(graph.edges(data=True), key=lambda e: (e[0], e[1])), start=1
        )
    ]

    return AnalysisGraphResponse(
        nodes=nodes,
        edges=edges,
        metadata=GraphMetadata(graph_type="module_dependency", is_approximate=False),
    )


def _build_function_call_graph_response(db: Session, analysis: Analysis) -> AnalysisGraphResponse:
    """Build approximate function_call graph payload via NetworkX."""
    file_rows = list(
        db.scalars(select(SourceFile).where(SourceFile.project_id == analysis.project_id)).all()
    )
    file_paths = {sf.id: sf.file_path for sf in file_rows}

    symbols = list(
        db.scalars(
            select(Symbol)
            .where(Symbol.analysis_id == analysis.id, Symbol.symbol_type != "class")
            .order_by(Symbol.start_line.asc())
        ).all()
    )
    deps = list(
        db.scalars(
            select(Dependency).where(
                Dependency.analysis_id == analysis.id,
                Dependency.relationship_type == "calls",
            )
        ).all()
    )

    graph = nx.DiGraph()
    for sym in symbols:
        fpath = file_paths.get(sym.file_id, "")
        label = f"{fpath}:{sym.name}" if fpath else sym.name
        graph.add_node(str(sym.id), label=label, type=sym.symbol_type)

    for dep in deps:
        if dep.source_symbol_id and dep.target_symbol_id:
            src = str(dep.source_symbol_id)
            dst = str(dep.target_symbol_id)
            if src in graph and dst in graph:
                graph.add_edge(src, dst, type="calls")

    nodes = [
        GraphNode(id=node_id, label=attrs["label"], type=attrs["type"])
        for node_id, attrs in graph.nodes(data=True)
    ]
    edges = [
        GraphEdge(
            id=f"call-{idx}",
            source=src,
            target=dst,
            type=attrs["type"],
        )
        for idx, (src, dst, attrs) in enumerate(
            sorted(graph.edges(data=True), key=lambda e: (e[0], e[1])), start=1
        )
    ]

    return AnalysisGraphResponse(
        nodes=nodes,
        edges=edges,
        metadata=GraphMetadata(graph_type="function_call", is_approximate=True),
    )
