import stat

from pathlib import Path, PurePosixPath
from zipfile import (
    ZipFile,
    BadZipFile,
    ZIP_STORED,
    ZIP_DEFLATED,
)


# Excel archive security limits.
MAX_XLSX_ARCHIVE_ENTRIES = 10_000

MAX_XLSX_UNCOMPRESSED_SIZE = 512 * 1024 * 1024

MAX_XLSX_ENTRY_SIZE = 256 * 1024 * 1024

MAX_XLSX_COMPRESSION_RATIO = 1000

CSV_SAMPLE_SIZE = 64 * 1024


class FileSecurityError(ValueError):
    """Raised when an uploaded file fails security validation."""


def validate_csv_file(file_path: str | Path) -> None:
    """Reject common binary formats disguised as CSV files."""

    path = Path(file_path)

    with path.open("rb") as file:
        sample = file.read(CSV_SAMPLE_SIZE)

    if not sample:
        raise FileSecurityError(
            "The uploaded CSV file is empty."
        )

    binary_signatures = (
        b"PK\x03\x04",
        b"PK\x05\x06",
        b"%PDF-",
        b"\x89PNG\r\n\x1a\n",
        b"\xff\xd8\xff",
        b"\x7fELF",
        b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",
        b"\x1f\x8b",
    )

    if sample.startswith(binary_signatures):
        raise FileSecurityError(
            "The uploaded file is not a valid CSV text file."
        )

    if b"\x00" in sample:
        raise FileSecurityError(
            "CSV files must use a supported text encoding."
        )

    invalid_controls = sum(
        byte < 32 and byte not in {9, 10, 13}
        for byte in sample
    )

    if invalid_controls:
        raise FileSecurityError(
            "The CSV file contains unsupported binary characters."
        )


def validate_xlsx_archive(file_path: str | Path) -> None:
    """Validate XLSX archive structure before workbook parsing."""

    path = Path(file_path)

    try:
        with ZipFile(path, "r") as archive:

            entries = archive.infolist()

            if not entries:
                raise FileSecurityError(
                    "The Excel archive is empty."
                )

            if len(entries) > MAX_XLSX_ARCHIVE_ENTRIES:
                raise FileSecurityError(
                    "The Excel archive contains too many entries."
                )

            total_uncompressed_size = 0

            names = set()

            for entry in entries:

                name = entry.filename

                normalized = name.replace("\\", "/")

                archive_path = PurePosixPath(normalized)

                # Reject suspicious archive paths.
                if (
                    archive_path.is_absolute()
                    or ".." in archive_path.parts
                    or ":" in normalized
                    or "\\" in name
                ):
                    raise FileSecurityError(
                        "The Excel archive contains unsafe paths."
                    )

                if normalized in names:
                    raise FileSecurityError(
                        "The Excel archive contains duplicate entries."
                    )

                names.add(normalized)

                # Reject symbolic links.
                mode = entry.external_attr >> 16

                if stat.S_ISLNK(mode):
                    raise FileSecurityError(
                        "Symbolic links are not allowed in Excel archives."
                    )

                # Reject encrypted entries.
                if entry.flag_bits & 0x1:
                    raise FileSecurityError(
                        "Encrypted Excel workbooks are not supported."
                    )

                if entry.compress_type not in {
                    ZIP_STORED,
                    ZIP_DEFLATED,
                }:
                    raise FileSecurityError(
                        "Unsupported Excel compression format."
                    )

                if entry.file_size > MAX_XLSX_ENTRY_SIZE:
                    raise FileSecurityError(
                        "An Excel archive entry exceeds the allowed size."
                    )

                total_uncompressed_size += entry.file_size

                if (
                    total_uncompressed_size
                    > MAX_XLSX_UNCOMPRESSED_SIZE
                ):
                    raise FileSecurityError(
                        "The decompressed Excel workbook exceeds "
                        "the allowed size."
                    )

                if entry.file_size > 1024 * 1024:
                    ratio = (
                        entry.file_size
                        / max(entry.compress_size, 1)
                    )

                    if ratio > MAX_XLSX_COMPRESSION_RATIO:
                        raise FileSecurityError(
                            "The Excel archive has an unsafe "
                            "compression ratio."
                        )

            required_entries = {
                "[Content_Types].xml",
                "_rels/.rels",
                "xl/workbook.xml",
            }

            if not required_entries.issubset(names):
                raise FileSecurityError(
                    "The uploaded file is not a valid XLSX workbook."
                )

            if not any(
                name.startswith("xl/worksheets/")
                and name.endswith(".xml")
                for name in names
            ):
                raise FileSecurityError(
                    "The Excel workbook contains no worksheet data."
                )

            # Reject embedded VBA projects.
            if any(
                name.lower().endswith("vbaproject.bin")
                for name in names
            ):
                raise FileSecurityError(
                    "Macro-enabled Excel workbooks are not supported."
                )

    except FileSecurityError:
        raise

    except (
        BadZipFile,
        OSError,
        RuntimeError,
        NotImplementedError,
    ) as exc:
        raise FileSecurityError(
            "The uploaded Excel workbook is invalid or corrupted."
        ) from exc


def validate_uploaded_file(
    file_path: str | Path,
    extension: str,
) -> None:
    """Apply content validation based on the uploaded file format."""

    extension = extension.lower()

    if extension == "csv":
        validate_csv_file(file_path)

    elif extension == "xlsx":
        validate_xlsx_archive(file_path)

    else:
        raise FileSecurityError(
            "Unsupported file format. Upload CSV or XLSX."
        )