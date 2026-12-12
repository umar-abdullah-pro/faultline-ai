from dataclasses import dataclass, field
from pathlib import PurePosixPath

import tree_sitter
import tree_sitter_javascript
import tree_sitter_typescript


@dataclass(frozen=True)
class ParsedSymbol:
    """Source symbol extracted by Tree-sitter."""

    name: str
    symbol_type: str
    start_line: int
    end_line: int


@dataclass(frozen=True)
class ParsedImport:
    """Import or require statement extracted by Tree-sitter."""

    specifier: str
    line: int
    kind: str


@dataclass(frozen=True)
class ParsedCall:
    """Approximate static call expression inside an enclosing symbol."""

    caller_name: str
    callee_name: str
    line: int


@dataclass(frozen=True)
class ParsedFileResult:
    """Complete parse result for a single source file."""

    symbols: list[ParsedSymbol] = field(default_factory=list)
    imports: list[ParsedImport] = field(default_factory=list)
    calls: list[ParsedCall] = field(default_factory=list)
    has_syntax_error: bool = False


_JS_LANGUAGE = tree_sitter.Language(tree_sitter_javascript.language())
_TS_LANGUAGE = tree_sitter.Language(tree_sitter_typescript.language_typescript())
_TSX_LANGUAGE = tree_sitter.Language(tree_sitter_typescript.language_tsx())


def _language_for_path(file_path: str) -> tree_sitter.Language:
    """Select the Tree-sitter grammar matching the file extension."""
    suffix = PurePosixPath(file_path).suffix.lower()
    if suffix == ".tsx":
        return _TSX_LANGUAGE
    if suffix in {".ts", ".mts", ".cts"}:
        return _TS_LANGUAGE
    return _JS_LANGUAGE


def _node_text(node: tree_sitter.Node | None, source_bytes: bytes) -> str:
    """Decode UTF-8 slice for a Tree-sitter node."""
    if node is None:
        return ""
    return source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _strip_quotes(text: str) -> str:
    """Strip surrounding single, double, or backtick quotes from a string literal."""
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"', "`"}:
        return text[1:-1]
    return text


def _infer_assigned_name(node: tree_sitter.Node, source_bytes: bytes) -> str:
    """Infer identifier name for arrow functions or function expressions from parent AST."""
    parent = node.parent
    if parent is None:
        return "<anonymous>"

    if parent.type == "variable_declarator":
        name_node = parent.child_by_field_name("name")
        return _node_text(name_node, source_bytes) or "<anonymous>"

    if parent.type == "assignment_expression":
        left_node = parent.child_by_field_name("left")
        return _node_text(left_node, source_bytes) or "<anonymous>"

    if parent.type == "pair":
        key_node = parent.child_by_field_name("key")
        return _strip_quotes(_node_text(key_node, source_bytes)) or "<anonymous>"

    if parent.type == "public_field_definition":
        name_node = parent.child_by_field_name("name")
        return _node_text(name_node, source_bytes) or "<anonymous>"

    return "<anonymous>"


def _extract_require_or_dynamic_import(
    node: tree_sitter.Node, source_bytes: bytes
) -> ParsedImport | None:
    """Extract specifier from require('...') or dynamic import('...')."""
    func_node = node.child_by_field_name("function")
    args_node = node.child_by_field_name("arguments")
    if func_node is None or args_node is None:
        return None

    callee = _node_text(func_node, source_bytes).strip()
    if callee not in {"require", "import"}:
        return None

    for child in args_node.named_children:
        if child.type in {"string", "template_string"}:
            specifier = _strip_quotes(_node_text(child, source_bytes)).strip()
            if specifier:
                kind = "require" if callee == "require" else "dynamic_import"
                return ParsedImport(
                    specifier=specifier,
                    line=node.start_point.row + 1,
                    kind=kind,
                )
        break
    return None


def parse_source_code(file_path: str, source_code: str) -> ParsedFileResult:
    """Parse JS/TS source code with Tree-sitter and extract symbols and imports."""
    if not source_code.strip():
        return ParsedFileResult()

    source_bytes = source_code.encode("utf-8", errors="replace")
    parser = tree_sitter.Parser(_language_for_path(file_path))
    tree = parser.parse(source_bytes)

    symbols: list[ParsedSymbol] = []
    imports: list[ParsedImport] = []
    calls: list[ParsedCall] = []

    def visit(
        node: tree_sitter.Node,
        current_class: str | None = None,
        current_callable: str | None = None,
    ) -> None:
        node_type = node.type

        if node_type in {"function_declaration", "generator_function_declaration"}:
            name = _node_text(node.child_by_field_name("name"), source_bytes) or "<anonymous>"
            symbols.append(
                ParsedSymbol(
                    name=name,
                    symbol_type="function",
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                )
            )
            for child in node.children:
                visit(child, current_class=current_class, current_callable=name)
            return

        if node_type in {"function_expression", "generator_function"}:
            explicit_name = _node_text(node.child_by_field_name("name"), source_bytes)
            name = explicit_name or _infer_assigned_name(node, source_bytes)
            symbols.append(
                ParsedSymbol(
                    name=name,
                    symbol_type="function",
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                )
            )
            for child in node.children:
                visit(child, current_class=current_class, current_callable=name)
            return

        if node_type == "arrow_function":
            name = _infer_assigned_name(node, source_bytes)
            symbols.append(
                ParsedSymbol(
                    name=name,
                    symbol_type="arrow_function",
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                )
            )
            for child in node.children:
                visit(child, current_class=current_class, current_callable=name)
            return

        if node_type in {"class_declaration", "abstract_class_declaration"}:
            class_name = _node_text(node.child_by_field_name("name"), source_bytes) or "<anonymous>"
            symbols.append(
                ParsedSymbol(
                    name=class_name,
                    symbol_type="class",
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                )
            )
            for child in node.children:
                visit(child, current_class=class_name, current_callable=current_callable)
            return

        if node_type == "method_definition":
            method_name = _node_text(node.child_by_field_name("name"), source_bytes) or "<anonymous>"
            qualified = f"{current_class}.{method_name}" if current_class else method_name
            symbols.append(
                ParsedSymbol(
                    name=qualified,
                    symbol_type="method",
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                )
            )
            for child in node.children:
                visit(child, current_class=current_class, current_callable=qualified)
            return

        if node_type in {"import_statement", "export_statement"}:
            source_node = node.child_by_field_name("source")
            if source_node is not None:
                specifier = _strip_quotes(_node_text(source_node, source_bytes)).strip()
                if specifier:
                    imports.append(
                        ParsedImport(
                            specifier=specifier,
                            line=node.start_point.row + 1,
                            kind="import" if node_type == "import_statement" else "reexport",
                        )
                    )

        elif node_type == "call_expression":
            parsed_imp = _extract_require_or_dynamic_import(node, source_bytes)
            if parsed_imp is not None:
                imports.append(parsed_imp)
            elif current_callable is not None and current_callable != "<anonymous>":
                func_node = node.child_by_field_name("function")
                if func_node is not None:
                    if func_node.type == "identifier":
                        callee = _node_text(func_node, source_bytes).strip()
                    elif func_node.type == "member_expression":
                        prop_node = func_node.child_by_field_name("property")
                        callee = _node_text(prop_node, source_bytes).strip()
                    else:
                        callee = ""
                    if callee and callee not in {"require", "import"}:
                        calls.append(
                            ParsedCall(
                                caller_name=current_callable,
                                callee_name=callee,
                                line=node.start_point.row + 1,
                            )
                        )

        for child in node.children:
            visit(child, current_class=current_class, current_callable=current_callable)

    visit(tree.root_node)

    return ParsedFileResult(
        symbols=symbols,
        imports=imports,
        calls=calls,
        has_syntax_error=tree.root_node.has_error,
    )
