from dataclasses import dataclass
import hashlib
import io
from pathlib import Path, PurePosixPath
import stat
import zipfile

from app.core.exceptions import ApiError

JS_EXTENSIONS = {".js", ".jsx", ".mjs", ".cjs"}
TS_EXTENSIONS = {".ts", ".tsx", ".mts", ".cts"}
SUPPORTED_EXTENSIONS = JS_EXTENSIONS | TS_EXTENSIONS

EXCLUDED_DIRS = {
    "node_modules",
    ".git",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".output",
    "coverage",
    ".turbo",
    ".cache",
    "__pycache__",
}

EXCLUDED_SECRET_FILES = {
    ".env",
    ".npmrc",
    ".pypirc",
    ".netrc",
    "id_rsa",
    "id_ed25519",
    "credentials.json",
    "secrets.json",
}

EXCLUDED_SECRET_EXTENSIONS = {".pem", ".key", ".p12", ".pfx", ".crt", ".der"}

CHUNK_SIZE = 65536


@dataclass(frozen=True)
class ExtractedSourceFile:
    """Validated source file extracted into the project storage directory."""

    file_path: str
    content_hash: str
    line_count: int
    language_group: str


def _validate_archive_entry_parts(raw_name: str) -> list[str]:
    """Validate raw ZIP member path and return clean POSIX segments."""
    if not raw_name or "\x00" in raw_name:
        raise ApiError(422, "INVALID_ARCHIVE", "Archive contains an invalid file path.")

    if raw_name.startswith("/") or raw_name.startswith("\\"):
        raise ApiError(422, "INVALID_ARCHIVE", f"Absolute path rejected: {raw_name}")

    normalized = raw_name.replace("\\", "/")
    parts = [part for part in normalized.split("/") if part != ""]

    if not parts:
        raise ApiError(422, "INVALID_ARCHIVE", "Archive contains an empty path.")

    first_segment = parts[0]
    if ":" in first_segment or (len(first_segment) >= 2 and first_segment[1] == ":"):
        raise ApiError(422, "INVALID_ARCHIVE", f"Drive path rejected: {raw_name}")

    for part in parts:
        if part in (".", ".."):
            raise ApiError(422, "INVALID_ARCHIVE", f"Path traversal rejected: {raw_name}")

    return parts


def _is_symlink_entry(info: zipfile.ZipInfo) -> bool:
    """Return True when the ZIP entry encodes a POSIX symlink."""
    unix_mode = (info.external_attr >> 16) & 0xFFFF
    return stat.S_ISLNK(unix_mode)


def _is_excluded_or_unsupported(parts: list[str]) -> bool:
    """Return True if path resides in excluded dirs, is a secret, or is unsupported."""
    if any(part.lower() in EXCLUDED_DIRS for part in parts[:-1]):
        return True

    filename = parts[-1]
    lower_name = filename.lower()

    if lower_name in EXCLUDED_SECRET_FILES or lower_name.startswith(".env."):
        return True

    suffix = PurePosixPath(lower_name).suffix
    if suffix in EXCLUDED_SECRET_EXTENSIONS:
        return True

    return suffix not in SUPPORTED_EXTENSIONS


def _strip_common_root_prefix(entries: list[tuple[zipfile.ZipInfo, list[str]]]) -> list[tuple[zipfile.ZipInfo, list[str]]]:
    """Strip a single common root folder (e.g. repo-main/) when all entries share it."""
    if not entries:
        return entries

    first_parts = {parts[0] for _, parts in entries}
    if len(first_parts) == 1 and all(len(parts) > 1 for _, parts in entries):
        return [(info, parts[1:]) for info, parts in entries]
    return entries


def extract_repository_zip(
    archive_bytes: bytes,
    dest_dir: Path,
    max_upload_bytes: int,
    max_extracted_bytes: int,
    max_entries: int,
) -> tuple[list[ExtractedSourceFile], str]:
    """Validate and safely extract supported JS/TS files from a ZIP archive."""
    if len(archive_bytes) > max_upload_bytes:
        raise ApiError(
            413,
            "ARCHIVE_TOO_LARGE",
            f"Archive exceeds maximum upload size of {max_upload_bytes // (1024 * 1024)} MB.",
        )

    try:
        zf_cm = zipfile.ZipFile(io.BytesIO(archive_bytes))
    except zipfile.BadZipFile as exc:
        raise ApiError(422, "INVALID_ARCHIVE", "Uploaded file is not a valid ZIP archive.") from exc

    with zf_cm as zf:
        infos = zf.infolist()
        if len(infos) > max_entries:
            raise ApiError(
                422,
                "INVALID_ARCHIVE",
                f"Archive exceeds maximum entry count of {max_entries}.",
            )

        candidate_entries: list[tuple[zipfile.ZipInfo, list[str]]] = []
        for info in infos:
            if _is_symlink_entry(info):
                raise ApiError(422, "INVALID_ARCHIVE", f"Symlink entry rejected: {info.filename}")

            parts = _validate_archive_entry_parts(info.filename)
            if info.is_dir():
                continue
            if _is_excluded_or_unsupported(parts):
                continue
            candidate_entries.append((info, parts))

        if not candidate_entries:
            raise ApiError(
                422,
                "INVALID_ARCHIVE",
                "Archive contains no supported JavaScript or TypeScript source files.",
            )

        normalized_entries = _strip_common_root_prefix(candidate_entries)
        dest_dir.mkdir(parents=True, exist_ok=True)
        resolved_root = dest_dir.resolve()

        total_extracted = 0
        extracted_files: list[ExtractedSourceFile] = []
        seen_languages: set[str] = set()
        seen_paths: set[str] = set()

        for info, parts in normalized_entries:
            rel_posix = PurePosixPath(*parts).as_posix()
            if rel_posix in seen_paths:
                continue
            seen_paths.add(rel_posix)

            target_path = (resolved_root / rel_posix).resolve()
            if not target_path.is_relative_to(resolved_root):
                raise ApiError(422, "INVALID_ARCHIVE", f"Path escapes project root: {rel_posix}")

            target_path.parent.mkdir(parents=True, exist_ok=True)
            hasher = hashlib.sha256()
            file_chunks: list[bytes] = []

            with zf.open(info, "r") as src_stream:
                while True:
                    chunk = src_stream.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    total_extracted += len(chunk)
                    if total_extracted > max_extracted_bytes:
                        raise ApiError(
                            413,
                            "ARCHIVE_TOO_LARGE",
                            f"Extracted contents exceed maximum limit of {max_extracted_bytes // (1024 * 1024)} MB.",
                        )
                    hasher.update(chunk)
                    file_chunks.append(chunk)

            raw_bytes = b"".join(file_chunks)
            target_path.write_bytes(raw_bytes)

            text_content = raw_bytes.decode("utf-8", errors="replace")
            line_count = len(text_content.splitlines())
            suffix = PurePosixPath(rel_posix).suffix.lower()
            lang_group = "typescript" if suffix in TS_EXTENSIONS else "javascript"
            seen_languages.add(lang_group)

            extracted_files.append(
                ExtractedSourceFile(
                    file_path=rel_posix,
                    content_hash=hasher.hexdigest(),
                    line_count=line_count,
                    language_group=lang_group,
                )
            )

    if seen_languages == {"javascript"}:
        project_language = "javascript"
    elif seen_languages == {"typescript"}:
        project_language = "typescript"
    else:
        project_language = "mixed"

    return extracted_files, project_language
