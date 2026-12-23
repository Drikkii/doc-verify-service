"""Deterministic verification of a recognised document. No AI here."""
import re
from dataclasses import asdict, dataclass
from datetime import date

from .inn import validate_inn, validate_kpp
from .schema import Document

RATES = {"22%": 0.22, "20%": 0.2, "10%": 0.1, "7%": 0.07, "5%": 0.05, "0%": 0.0, "без НДС": 0.0}

LINE_LABEL = {
    "kind": "товар или услуга", "name": "наименование", "code": "артикул", "unit": "ед. изм.",
    "qty": "количество", "price": "цена", "sum_without_vat": "сумма без НДС", "vat_rate": "ставка НДС",
    "vat_sum": "НДС", "sum_with_vat": "сумма с НДС", "country": "страна происхождения",
    "customs_decl": "номер ТД",
}
HEADER_LABEL = {
    "doc_type": "вид документа", "number": "номер", "date": "дата", "supplier_name": "поставщик",
    "supplier_inn": "ИНН поставщика", "supplier_kpp": "КПП поставщика", "buyer_name": "покупатель",
    "buyer_inn": "ИНН покупателя", "buyer_kpp": "КПП покупателя", "total_without_vat": "итог без НДС",
    "total_vat": "итог НДС", "total_with_vat": "итог с НДС",
}


@dataclass
class Issue:
    line: int | None  # index in doc.lines, None for header and totals
    field: str
    message: str

    def as_dict(self) -> dict:
        return asdict(self)


def near(a: float, b: float, tolerance: float) -> bool:
    return abs(a - b) <= tolerance + 1e-9


def money(v: float) -> str:
    return f"{v:,.2f}".replace(",", " ").replace(".", ",")


def check_document(doc: Document, today: date | None = None) -> list[Issue]:
    issues: list[Issue] = []

    def add(line: int | None, field: str, message: str) -> None:
        issues.append(Issue(line, field, message))

    _check_header(doc, today or date.today(), add)
    _check_lines(doc, add)
    _check_totals(doc, add)
    return issues


def unique_messages(issues: list[Issue]) -> list[str]:
    return list(dict.fromkeys(i.message for i in issues))


def _check_header(doc: Document, today: date, add) -> None:
    if not doc.number:
        add(None, "number", "не найден номер документа")
    _check_date(doc.date, today, add)
    # KPP is mandatory only for the supplier in UPD / VAT invoices
    kpp_required = doc.doc_type in ("УПД", "Счёт-фактура")
    for who, party, label in (("supplier", doc.supplier, "поставщика"), ("buyer", doc.buyer, "покупателя")):
        if not party.name:
            add(None, f"{who}_name", f"не найдено название {label}")
        kind, error = validate_inn(party.inn)
        if error:
            add(None, f"{who}_inn", f"ИНН {label}: {error}")
        kpp_error = validate_kpp(party.kpp)
        if kpp_error:
            add(None, f"{who}_kpp", f"КПП {label}: {kpp_error}")
        if who == "supplier" and kpp_required and kind == "org" and not party.kpp:
            add(None, "supplier_kpp", "у организации-поставщика не найден КПП")
    for f in doc.doubtful:
        add(None, f, f"нечётко видно: {HEADER_LABEL.get(f, f)}")


def _check_date(value: str, today: date, add) -> None:
    if not value:
        add(None, "date", "не найдена дата документа")
        return
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        parsed = date.fromisoformat(value)
    except ValueError:
        add(None, "date", f"непонятная дата «{value}»")
        return
    if parsed > today:
        add(None, "date", "дата документа в будущем")
    if (today - parsed).days > 366:
        add(None, "date", "документу больше года, проверьте дату")


def _check_lines(doc: Document, add) -> None:
    if not doc.lines:
        add(None, "lines", "не найдено ни одной товарной строки")
    for i, line in enumerate(doc.lines):
        n = f"стр. {line.n}"
        qty, price, net = line.qty, line.price, line.sum_without_vat
        # services often have only an amount
        sum_only = line.kind == "услуга" and qty is None and price is None and net is not None
        required = ["sum_without_vat"] if sum_only else ["qty", "price", "sum_without_vat"]
        for f in required:
            if getattr(line, f) is None:
                add(i, f, f"{n}: не распознано поле «{LINE_LABEL[f]}»")
        if qty is not None and price is not None and net is not None:
            calc = qty * price
            # the price is rounded to kopecks, so allow half a kopeck per unit
            if not near(calc, net, 0.01 + abs(qty) * 0.005):
                add(i, "sum_without_vat", f"{n}: количество × цена = {money(calc)}, а в документе {money(net)}")
        if not line.vat_rate:
            add(i, "vat_rate", f"{n}: не указана ставка НДС")
        rate = RATES.get(line.vat_rate)
        vat = line.vat_sum or 0.0
        if rate is not None and net is not None and not near(net * rate, vat, 0.02):
            add(i, "vat_sum", f"{n}: НДС {line.vat_rate} от {money(net)} = {money(net * rate)}, а в документе {money(vat)}")
        if net is not None and line.sum_with_vat is not None and not near(net + vat, line.sum_with_vat, 0.01):
            add(i, "sum_with_vat",
                f"{n}: сумма без НДС + НДС = {money(net + vat)}, а в документе {money(line.sum_with_vat)}")
        foreign = line.country and not re.match(r"(росси|рф\b|643)", line.country.strip(), re.IGNORECASE)
        if line.kind != "услуга" and foreign and not line.customs_decl:
            add(i, "customs_decl",
                f"{n}: страна происхождения «{line.country}», но не найден номер таможенной декларации")
        note = f" ({line.note})" if line.note else ""
        for f in dict.fromkeys(line.doubtful):
            add(i, f, f"{n}: нечётко видно «{LINE_LABEL.get(f, f)}»{note}")


def _check_totals(doc: Document, add) -> None:
    if not doc.lines:
        return
    for key, field, label in (
        ("sum_without_vat", "total_without_vat", "без НДС"),
        ("vat_sum", "total_vat", "НДС"),
        ("sum_with_vat", "total_with_vat", "с НДС"),
    ):
        stated = getattr(doc.totals, key)
        actual = sum(getattr(line, key) or 0.0 for line in doc.lines)
        if stated is not None and not near(actual, stated, 0.05):
            add(None, field, f"итог {label}: сумма строк {money(actual)}, а в документе {money(stated)}")
