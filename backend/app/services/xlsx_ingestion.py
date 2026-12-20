from app.services.bounded_csv_writer import (
    BoundedCSVWriter,
)

from app.services.storage_capacity import (
    StorageCapacityError,
    ensure_storage_capacity,
)

from app.services.storage_lifecycle import get_xlsx_temp_dir


import csv
import math
import tempfile
from datetime import date, datetime, time
from pathlib import Path

from openpyxl import load_workbook

from app.services.dataset_store import save_csv_file


def _normalize_headers(values: tuple) -> list[str]:
    """Create valid, unique column names from the Excel header row."""

    headers = []
    used = set()
    counts = {}

    for index, value in enumerate(values):
        name = str(value).strip() if value is not None else ""

        if not name:
            name = f"Unnamed: {index}"

        candidate = name
        suffix = counts.get(name, 0)

        while candidate in used:
            suffix += 1
            candidate = f"{name}.{suffix}"

        counts[name] = suffix
        used.add(candidate)
        headers.append(candidate)

    if not headers:
        raise ValueError("The XLSX worksheet does not contain columns.")

    return headers


def _serialize_cell(value) -> str:
    """Convert Excel cell values into CSV-compatible values."""

    if value is None:
        return ""

    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"

    if isinstance(value, (datetime, date, time)):
        return value.isoformat()

    if isinstance(value, float) and math.isnan(value):
        return ""

    return str(value)


def _trim_trailing_empty_cells(values: tuple) -> list:
    """Remove unused trailing cells caused by inflated worksheet dimensions."""

    values = list(values)

    while values and values[-1] is None:
        values.pop()

    return values


def save_xlsx_file(
    xlsx_path: str | Path,
    filename: str,
    max_rows: int = 100_000,
    max_columns: int = 200,
) -> str:
    """
    Stream the active Excel worksheet into a temporary CSV file,
    then reuse the existing DuckDB CSV-to-Parquet storage pipeline.
    """

    xlsx_path = Path(xlsx_path)

    if not xlsx_path.exists():
        raise FileNotFoundError("XLSX file was not found.")

    if xlsx_path.suffix.lower() != ".xlsx":
        raise ValueError("Only XLSX workbooks are supported.")

    workbook = None
    csv_path = None

    try:
        ensure_storage_capacity(1)

        workbook = load_workbook(
            filename=xlsx_path,
            read_only=True,
            data_only=True,
            keep_links=False,
            keep_vba=False,
        )

        if not workbook.sheetnames:
            raise ValueError("The Excel workbook contains no worksheets.")

        worksheet = workbook.active

        if worksheet.sheet_state != "visible":
            raise ValueError(
                "The active Excel worksheet must be visible."
            )

        if (
            worksheet.max_column is not None
            and worksheet.max_column > max_columns
        ):
            raise ValueError(
                f"Worksheet exceeds the {max_columns} column limit."
            )

        if (
            worksheet.max_row is not None
            and worksheet.max_row > max_rows + 1
        ):
            raise ValueError(
                f"Worksheet exceeds the {max_rows:,} row limit."
            )

        rows = worksheet.iter_rows(values_only=True)

        header_row = next(rows, None)

        if header_row is None:
            raise ValueError("The uploaded XLSX worksheet is empty.")

        header_values = _trim_trailing_empty_cells(header_row)

        headers = _normalize_headers(tuple(header_values))

        if len(headers) > max_columns:
            raise ValueError(
                f"Dataset exceeds the {max_columns} column limit."
            )

        with tempfile.NamedTemporaryFile(
            dir=get_xlsx_temp_dir(),
            mode="wb",
            suffix=".csv",
            prefix="datamind_xlsx_",
            delete=False,
        ) as temp_file:

            csv_path = Path(temp_file.name)
            bounded_writer = BoundedCSVWriter(temp_file)
            writer = csv.writer(bounded_writer)

            writer.writerow(headers)

            written_rows = 0
            pending_blank_rows = 0
            has_data = False

            for row_index, row in enumerate(rows, start=1):

                if row_index > max_rows:
                    raise ValueError(
                        f"XLSX dataset exceeds the "
                        f"{max_rows:,} row limit."
                    )

                values = _trim_trailing_empty_cells(row)

                if len(values) > max_columns:
                    raise ValueError(
                        f"Dataset exceeds the {max_columns} column limit."
                    )

                if len(values) > len(headers):
                    raise ValueError(
                        "The worksheet contains data beyond "
                        "the header columns."
                    )

                values = values[:len(headers)]
                values.extend([""] * (len(headers) - len(values)))

                serialized = [
                    _serialize_cell(value)
                    for value in values
                ]

                if not any(value.strip() for value in serialized):
                    pending_blank_rows += 1
                    continue

                has_data = True

                rows_to_write = pending_blank_rows + 1

                if written_rows + rows_to_write > max_rows:
                    raise ValueError(
                        f"XLSX dataset exceeds the "
                        f"{max_rows:,} row limit."
                    )

                for _ in range(pending_blank_rows):
                    writer.writerow([""] * len(headers))

                pending_blank_rows = 0

                writer.writerow(serialized)
                written_rows += rows_to_write

            if not has_data:
                raise ValueError(
                    "The uploaded XLSX worksheet contains no data rows."
                )

            bounded_writer.flush()

        return save_csv_file(
            csv_path=csv_path,
            filename=filename,
            max_rows=max_rows,
            max_columns=max_columns,
        )

    except StorageCapacityError:
        raise

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError(
            "Unable to process the Excel workbook. "
            "Check that it is valid and supported."
        ) from exc

    finally:
        if workbook is not None:
            workbook.close()

        if csv_path is not None and csv_path.exists():
            csv_path.unlink()
