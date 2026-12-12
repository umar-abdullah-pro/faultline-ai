import uuid

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.models import Analysis, Dependency, Project, SourceFile, Symbol
from app.services.graph_service import (
    build_and_persist_dependencies,
    get_analysis_graph,
    resolve_relative_import,
)
from app.services.parser_service import ParsedCall, ParsedImport


def test_resolve_relative_imports_variants() -> None:
    known = {
        "src/server.js",
        "src/payment.js",
        "src/utils/index.ts",
        "src/types.tsx",
    }

    assert resolve_relative_import("src/server.js", "./payment", known) == "src/payment.js"
    assert resolve_relative_import("src/server.js", "./payment.js", known) == "src/payment.js"
    assert resolve_relative_import("src/server.js", "./utils", known) == "src/utils/index.ts"
    assert resolve_relative_import("src/utils/index.ts", "../types", known) == "src/types.tsx"
    # TS ESM .js specifier resolving to .tsx/.ts
    assert resolve_relative_import("src/utils/index.ts", "../types.js", known) == "src/types.tsx"
    # Non-relative / external and missing / root-escaping imports
    assert resolve_relative_import("src/server.js", "express", known) is None
    assert resolve_relative_import("src/server.js", "./missing", known) is None
    assert resolve_relative_import("src/server.js", "../../outside", known) is None


def test_circular_duplicate_and_unresolved_imports_and_call_graph() -> None:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        project = Project(id=uuid.uuid4(), name="graph-test", root_path="graph-test", language="javascript")
        db.add(project)
        db.flush()

        file_a = SourceFile(
            id=uuid.uuid4(),
            project_id=project.id,
            file_path="src/a.js",
            content_hash="a" * 64,
            line_count=10,
        )
        file_b = SourceFile(
            id=uuid.uuid4(),
            project_id=project.id,
            file_path="src/b.js",
            content_hash="b" * 64,
            line_count=10,
        )
        db.add_all([file_a, file_b])
        db.flush()

        analysis = Analysis(id=uuid.uuid4(), project_id=project.id, status="completed")
        db.add(analysis)
        db.flush()

        sym_a = Symbol(
            id=uuid.uuid4(),
            analysis_id=analysis.id,
            file_id=file_a.id,
            name="fnA",
            symbol_type="function",
            start_line=1,
            end_line=5,
        )
        sym_b = Symbol(
            id=uuid.uuid4(),
            analysis_id=analysis.id,
            file_id=file_b.id,
            name="fnB",
            symbol_type="function",
            start_line=1,
            end_line=5,
        )
        db.add_all([sym_a, sym_b])
        db.flush()

        unresolved = build_and_persist_dependencies(
            db=db,
            analysis=analysis,
            source_files=[file_a, file_b],
            parsed_imports_by_file={
                file_a.id: [
                    ParsedImport("./b", 1, "import"),
                    ParsedImport("./b.js", 2, "require"),  # duplicate edge
                    ParsedImport("lodash", 3, "import"),  # external unresolved
                ],
                file_b.id: [
                    ParsedImport("./a", 1, "import"),  # circular import
                    ParsedImport("./nonexistent", 2, "import"),  # missing local file
                ],
            },
            parsed_calls_by_file={
                file_a.id: [ParsedCall("fnA", "fnB", 4)],
                file_b.id: [],
            },
            symbols_by_file={
                file_a.id: [sym_a],
                file_b.id: [sym_b],
            },
            include_dependencies=True,
            include_call_graph=True,
        )
        db.commit()

        assert len(unresolved) == 2
        assert {u["specifier"] for u in unresolved} == {"lodash", "./nonexistent"}

        import_deps = list(
            db.scalars(
                select(Dependency).where(
                    Dependency.analysis_id == analysis.id,
                    Dependency.relationship_type == "imports",
                )
            ).all()
        )
        assert len(import_deps) == 2

        module_graph = get_analysis_graph(db, analysis.id, graph_type="module_dependency")
        assert module_graph.metadata.graph_type == "module_dependency"
        assert module_graph.metadata.is_approximate is False
        assert len(module_graph.nodes) == 2
        assert len(module_graph.edges) == 2

        call_graph = get_analysis_graph(db, analysis.id, graph_type="function_call")
        assert call_graph.metadata.graph_type == "function_call"
        assert call_graph.metadata.is_approximate is True
        assert len(call_graph.nodes) == 2
        assert len(call_graph.edges) == 1
        assert call_graph.edges[0].type == "calls"

    engine.dispose()
