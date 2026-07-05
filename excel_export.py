"""
excel_export.py
בניית קובץ אקסל עם כל הדיווחים, בפורמט קריא בעברית (RTL).
"""

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Jerusalem")

CATEGORY_LABELS = {
    "pipi": "פיפי",
    "kaki": "קקי",
    "milk_fridge": "חלב למקרר",
    "ate_milk": "אכל חלב",
    "medicine": "לקחתי כדור",
    "vitamins": "ויטמינים",
    "milk_freeze": "חלב להקפאה",
}


def _details_to_text(category, details):
    if category == "milk_fridge":
        return f'בקבוק {details.get("bottle")} - {details.get("ml")} מ"ל'
    if category == "ate_milk":
        source = "מקרר" if details.get("source") == "fridge" else "הקפאה"
        bottle = f' (בקבוק {details.get("bottle")})' if details.get("bottle") else ""
        return f'{details.get("ml")} מ"ל מ{source}{bottle}'
    if category == "medicine":
        return details.get("medicine", "")
    if category == "vitamins":
        return details.get("who", "")
    if category == "milk_freeze":
        return f'{details.get("ml")} מ"ל'
    return ""


def build_excel(entries, output_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "מעקב תינוק"
    ws.sheet_view.rightToLeft = True

    headers = ["תאריך", "שעה", "קטגוריה", "פרטים", "דווח ע\"י"]
    ws.append(headers)
    header_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for e in entries:
        dt = datetime.fromisoformat(e["created_at"])
        dt = dt.astimezone(TZ)
        date_str = dt.strftime("%d/%m/%Y")
        time_str = dt.strftime("%H:%M")
        category_label = CATEGORY_LABELS.get(e["category"], e["category"])
        details_text = _details_to_text(e["category"], e["details"])
        ws.append([date_str, time_str, category_label, details_text, e.get("reported_by") or ""])

    widths = [14, 10, 16, 30, 16]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[chr(64 + i)].width = w

    wb.save(output_path)
    return output_path
