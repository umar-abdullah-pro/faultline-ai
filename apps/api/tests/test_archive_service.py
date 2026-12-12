import io
from pathlib import Path
import zipfile

import pytest

from app.core.exceptions import ApiError
from app.services.archive_service import extract_repository_zip


def _build_zip(entries: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries:
            zf.writestr(name, data)
    return buf.getvalue()


def test_extract_valid_zip_filters_secrets_and_unsupported(tmp_path: Path) -> None:
    archive = _build_zip(
        [
            ("payment-demo/src/server.js", b"import { pay } from './payment';\npay();\n"),
            ("payment-demo/src/types.ts", b"export function ok(): boolean { return true; }\n"),
            ("payment-demo/.env", b"SECRET_KEY=topsecret\n"),
            ("payment-demo/.env.production", b"API_KEY=leak\n"),
            ("payment-demo/certs/private.key", b"PRIVATE KEY"),
            ("payment-demo/node_modules/pkg/index.js", b"module.exports = 1;\n"),
            ("payment-demo/.git/config", b"[core]\n"),
            ("payment-demo/dist/bundle.js", b"console.log(1);\n"),
            ("payment-demo/README.md", b"# Hello\n"),
        ]
    )

    files, language = extract_repository_zip(
        archive_bytes=archive,
        dest_dir=tmp_path,
        max_upload_bytes=1024 * 1024,
        max_extracted_bytes=2 * 1024 * 1024,
        max_entries=100,
    )

    assert language == "mixed"
    assert [f.file_path for f in files] == ["src/server.js", "src/types.ts"]
    assert (tmp_path / "src/server.js").is_file()
    assert (tmp_path / "src/types.ts").is_file()
    assert not (tmp_path / ".env").exists()
    assert not (tmp_path / ".env.production").exists()
    assert not (tmp_path / "certs/private.key").exists()
    assert not (tmp_path / "node_modules").exists()
    assert not (tmp_path / "README.md").exists()


def test_rejects_invalid_zip(tmp_path: Path) -> None:
    with pytest.raises(ApiError) as exc:
        extract_repository_zip(b"not a zip", tmp_path, 1024, 2048, 50)
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "INVALID_ARCHIVE"


@pytest.mark.parametrize(
    "bad_path",
    [
        "../outside.js",
        "src/../../outside.js",
        "..\\outside.js",
        "/etc/passwd.js",
        "\\windows\\system32\\bad.js",
        "C:\\temp\\bad.js",
    ],
)
def test_rejects_path_traversal_and_absolute_paths(tmp_path: Path, bad_path: str) -> None:
    archive = _build_zip([(bad_path, b"console.log('bad');")])
    with pytest.raises(ApiError) as exc:
        extract_repository_zip(archive, tmp_path, 1024 * 1024, 1024 * 1024, 50)
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "INVALID_ARCHIVE"


def test_rejects_symlink_entry(tmp_path: Path) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        info = zipfile.ZipInfo("src/link.js")
        info.create_system = 3
        info.external_attr = 0o120777 << 16
        zf.writestr(info, b"/etc/passwd")

    with pytest.raises(ApiError) as exc:
        extract_repository_zip(buf.getvalue(), tmp_path, 1024 * 1024, 1024 * 1024, 50)
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "INVALID_ARCHIVE"


def test_rejects_oversized_upload_and_zip_bomb(tmp_path: Path) -> None:
    archive = _build_zip([("src/big.js", b"a" * 5000)])

    with pytest.raises(ApiError) as exc_upload:
        extract_repository_zip(archive, tmp_path, max_upload_bytes=10, max_extracted_bytes=10000, max_entries=50)
    assert exc_upload.value.status_code == 413
    assert exc_upload.value.detail["code"] == "ARCHIVE_TOO_LARGE"

    with pytest.raises(ApiError) as exc_extract:
        extract_repository_zip(archive, tmp_path, max_upload_bytes=100000, max_extracted_bytes=1000, max_entries=50)
    assert exc_extract.value.status_code == 413
    assert exc_extract.value.detail["code"] == "ARCHIVE_TOO_LARGE"


def test_rejects_excessive_entry_count(tmp_path: Path) -> None:
    entries = [(f"src/file_{i}.js", b"const x = 1;") for i in range(6)]
    archive = _build_zip(entries)

    with pytest.raises(ApiError) as exc:
        extract_repository_zip(archive, tmp_path, 1024 * 1024, 1024 * 1024, max_entries=5)
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == "INVALID_ARCHIVE"
