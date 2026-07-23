from openpyxl import Workbook
from openpyxl.styles import Alignment, Font


def export_results_to_excel(results, file_path="results.xlsx"):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Email Results"

    headers = ["Sender", "Email", "Subject", "Date"]
    sheet.append(headers)

    for item in results:
        sheet.append([
            item.get("sender", ""),
            item.get("email", ""),
            item.get("subject", ""),
            item.get("date", "")
        ])

    column_widths = {
        "A": 30,
        "B": 30,
        "C": 70,
        "D": 25
    }

    for column, width in column_widths.items():
        sheet.column_dimensions[column].width = width

    for row in sheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(
                wrap_text=True,
                vertical="top"
            )

    for cell in sheet[1]:
        cell.font = Font(bold=True)

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    try:
        workbook.save(file_path)
        print(f"Results exported to {file_path}")

    except PermissionError:
        print(
            f"Cannot save {file_path}. "
            "Please close the Excel file and try again."
        )