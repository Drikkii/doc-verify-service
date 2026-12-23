"""Excel report with doubtful cells highlighted."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill

from .checks import Issue, unique_messages
from .schema import Document

YELLOW = PatternFill("solid", fgColor="FFFF00")
COLUMNS = [
    ("n", "№", 5), ("kind", "Вид", 9), ("name", "Номенклатура", 45), ("code", "Артикул", 14),
    ("unit", "Ед. изм.", 9), ("qty", "Количество", 12), ("price", "Цена", 12),
    ("sum_without_vat", "Сумма", 14), ("vat_rate", "% НДС", 9), ("vat_sum", "НДС", 12),
    ("sum_with_vat", "Всего", 14), ("country", "Страна", 14), ("customs_decl", "Декларация", 28),
]


def _put(ws, row: int, column: int, value):
    """Write document text as data: a leading '=' must never become a formula."""
    cell = ws.cell(row, column, value)
    if isinstance(value, str):
        cell.data_type = "s"
    return cell


def build_workbook(doc: Document, issues: list[Issue]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Строки"
    for c, (_, header, width) in enumerate(COLUMNS, 1):
        _put(ws, 1, c, header).font = Font(bold=True)
        ws.column_dimensions[ws.cell(1, c).column_letter].width = width
    for i, line in enumerate(doc.lines):
        for c, (key, _, _) in enumerate(COLUMNS, 1):
            cell = _put(ws, i + 2, c, getattr(line, key))
            notes = [x.message for x in issues if x.line == i and x.field == key]
            if notes:
                cell.fill = YELLOW
                cell.comment = Comment("\n".join(notes), "checks")

    head = wb.create_sheet("Документ")
    head.column_dimensions["A"].width = 22
    head.column_dimensions["B"].width = 80
    rows = [
        ("Вид документа", doc.doc_type), ("Номер", doc.number), ("Дата", doc.date),
        ("Поставщик", doc.supplier.name), ("ИНН поставщика", doc.supplier.inn),
        ("Покупатель", doc.buyer.name), ("ИНН покупателя", doc.buyer.inn),
        ("Итого с НДС", doc.totals.sum_with_vat),
    ]
    rows += [("Проверить", m) for m in unique_messages(issues)] or [("Проверить", "замечаний нет")]
    for r, (label, value) in enumerate(rows, 1):
        _put(head, r, 1, label).font = Font(bold=True)
        _put(head, r, 2, value)

    out = BytesIO()
    wb.save(out)
    return out.getvalue()
