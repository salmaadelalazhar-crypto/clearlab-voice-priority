"""Excel export for patient context and prioritized report results."""

from __future__ import annotations

from pathlib import Path

from .analysis import CONTEXT_KEYS, ReportAnalysis


def export_excel(analysis: ReportAnalysis, destination: str | Path) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    language = analysis.language
    arabic = language == "ar"
    headers = (
        ["الأولوية", "التحليل", "النتيجة", "الوحدة", "المدى المرجعي", "الحالة"]
        if arabic
        else ["Priority", "Test", "Result", "Unit", "Reference range", "Status"]
    )
    priority_labels = (
        {0: "حرج", 1: "غير طبيعي", 2: "ضمن المرجع", 3: "غير مصنف"}
        if arabic
        else {0: "Critical flag", 1: "Flagged", 2: "Within range", 3: "Unclassified"}
    )
    status_labels = (
        {
            "critical": "تنبيه حرج في التقرير",
            "high": "أعلى من المدى المرجعي",
            "low": "أقل من المدى المرجعي",
            "abnormal": "مُعلّم كغير طبيعي",
            "normal": "ضمن المدى المرجعي",
            "unclassified": "غير مصنف",
        }
        if arabic
        else {
            "critical": "Critical flag in report",
            "high": "Above reference range",
            "low": "Below reference range",
            "abnormal": "Flagged abnormal",
            "normal": "Within reference range",
            "unclassified": "Unclassified",
        }
    )

    workbook = Workbook()
    results_sheet = workbook.active
    results_sheet.title = "النتائج المهمة" if arabic else "Key results"
    results_sheet.sheet_view.rightToLeft = arabic
    results_sheet.append(headers)
    for result in analysis.results:
        results_sheet.append(
            [
                priority_labels[result.priority],
                result.name,
                result.value,
                result.unit,
                result.reference_range,
                status_labels[result.status],
            ]
        )

    context_sheet = workbook.create_sheet("بيانات المريض" if arabic else "Patient context")
    context_sheet.sheet_view.rightToLeft = arabic
    context_sheet.append(["البيان", "القيمة"] if arabic else ["Item", "Value"])
    labels = CONTEXT_KEYS[language]
    for fact in analysis.facts:
        context_sheet.append([labels[fact.key], fact.value])
    if not analysis.facts:
        context_sheet.append(["لا تتوفر بيانات مستخرجة" if arabic else "No patient details extracted", ""])

    header_fill = PatternFill(fill_type="solid", fgColor="173C45")
    header_font = Font(name="Aptos", color="FFFFFF", bold=True, size=11)
    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions if sheet.max_row > 1 else "A1"
        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="right" if arabic else "left", vertical="center")
        for column_cells in sheet.columns:
            max_length = max((len(str(cell.value or "")) for cell in column_cells), default=8)
            sheet.column_dimensions[get_column_letter(column_cells[0].column)].width = min(max(max_length + 3, 12), 42)
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(horizontal="right" if arabic else "left", vertical="top", wrap_text=True)

    output = Path(destination)
    output.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output)
    return output