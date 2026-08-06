from __future__ import annotations

from pathlib import Path
from typing import Iterable, Mapping, Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from app_paths import RESULTS_XLSX_FILE


def export_results_to_excel(
    results: Iterable[Mapping[str, Any]],
    file_path: str | Path = RESULTS_XLSX_FILE,
) -> bool:
    destination = Path(file_path)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Email Results"

    sheet.append(["Sender", "Email", "Subject", "Date"])

    for item in results:
        sheet.append([
            item.get("sender", ""),
            item.get("email", ""),
            item.get("subject", ""),
            item.get("date", ""),
        ])

    for column, width in {"A": 30, "B": 30, "C": 70, "D": 25}.items():
        sheet.column_dimensions[column].width = width

    for row in sheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    for cell in sheet[1]:
        cell.font = Font(bold=True)

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    try:
        workbook.save(destination)
    except PermissionError:
        print(
            f"Cannot save {destination}. "
            "Close the Excel file and try again."
        )
        return False
    except OSError as error:
        print(f"Cannot save Excel file: {error}")
        return False

    print(f"Results exported to: {destination}")
    return True
