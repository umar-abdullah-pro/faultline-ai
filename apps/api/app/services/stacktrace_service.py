from dataclasses import dataclass, field
import re


_PAREN_FRAME_RE = re.compile(
    r"^\s*at\s+(?P<fn>.+?)\s+\((?P<loc>.+)\)\s*$"
)
_BARE_FRAME_RE = re.compile(
    r"^\s*at\s+(?P<loc>.+?)\s*$"
)
_LOC_WITH_LINE_COL_RE = re.compile(
    r"^(?P<path>.+?):(?P<line>\d+)(?::(?P<col>\d+))?$"
)


@dataclass(frozen=True)
class ParsedStackFrame:
    """Normalized representation of a single stack trace frame."""

    raw_line: str
    function_name: str | None
    file_path: str | None
    normalized_path: str | None
    line: int | None
    column: int | None
    is_internal: bool
    is_dependency: bool


@dataclass(frozen=True)
class ParsedStackTrace:
    """Parsed error header and ordered stack frames."""

    error_message: str
    frames: list[ParsedStackFrame] = field(default_factory=list)


def normalize_frame_path(raw_path: str) -> str:
    """Normalize Unix/Windows/file-URI paths into comparable forward-slash paths."""
    cleaned = raw_path.strip()
    if cleaned.startswith("file:///"):
        cleaned = cleaned[len("file:///") :]
    elif cleaned.startswith("file://"):
        cleaned = cleaned[len("file://") :]

    cleaned = cleaned.replace("\\", "/")

    # Strip Windows drive prefix (e.g. C:/...) when normalizing for suffix matching
    if len(cleaned) >= 3 and cleaned[1] == ":" and cleaned[2] == "/":
        cleaned = cleaned[3:]

    while cleaned.startswith("./"):
        cleaned = cleaned[2:]

    return cleaned.lstrip("/")


def _split_location(loc: str) -> tuple[str | None, int | None, int | None]:
    """Split location string into (file_path, line, column)."""
    trimmed = loc.strip()
    if not trimmed or trimmed in {"<anonymous>", "native"}:
        return trimmed or None, None, None

    # Handle node:internal/...:line:col or C:\path\file.js:line:col
    match = _LOC_WITH_LINE_COL_RE.match(trimmed)
    if match:
        path_part = match.group("path").strip()
        line_num = int(match.group("line"))
        col_str = match.group("col")
        col_num = int(col_str) if col_str is not None else None
        return path_part, line_num, col_num

    return trimmed, None, None


def _classify_location(raw_path: str | None, norm_path: str | None) -> tuple[bool, bool]:
    """Return (is_internal, is_dependency) flags for a frame location."""
    if not raw_path:
        return True, False

    lower_raw = raw_path.lower()
    if (
        lower_raw.startswith("node:")
        or lower_raw.startswith("internal/")
        or lower_raw in {"<anonymous>", "native"}
    ):
        return True, False

    if norm_path:
        parts = [p for p in norm_path.split("/") if p]
        if "node_modules" in parts:
            return False, True

    return False, False


def parse_stack_trace(stack_trace: str) -> ParsedStackTrace:
    """Parse common Node.js/V8 stack traces into structured frames."""
    if not stack_trace or not stack_trace.strip():
        return ParsedStackTrace(error_message="", frames=[])

    header_lines: list[str] = []
    frames: list[ParsedStackFrame] = []
    seen_frame = False

    for raw_line in stack_trace.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue

        paren_match = _PAREN_FRAME_RE.match(raw_line)
        bare_match = None if paren_match else _BARE_FRAME_RE.match(raw_line)

        if paren_match:
            seen_frame = True
            fn_name = paren_match.group("fn").strip()
            loc_str = paren_match.group("loc").strip()
        elif bare_match:
            seen_frame = True
            fn_name = None
            loc_str = bare_match.group("loc").strip()
        else:
            if not seen_frame:
                header_lines.append(stripped)
            continue

        raw_path, line_num, col_num = _split_location(loc_str)
        norm_path = normalize_frame_path(raw_path) if raw_path else None
        is_internal, is_dependency = _classify_location(raw_path, norm_path)

        frames.append(
            ParsedStackFrame(
                raw_line=stripped,
                function_name=fn_name,
                file_path=raw_path,
                normalized_path=norm_path,
                line=line_num,
                column=col_num,
                is_internal=is_internal,
                is_dependency=is_dependency,
            )
        )

    error_message = "\n".join(header_lines).strip()
    return ParsedStackTrace(error_message=error_message, frames=frames)
