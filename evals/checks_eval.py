"""Inject known errors into clean documents and measure what the checks catch. Offline."""
import random
from datetime import date

from app.checks import check_document

from .synthetic import make_document


def _wrong_vat(d):
    line = next((x for x in d.lines if x.vat_rate != "0%"), d.lines[0])
    line.vat_sum = round(line.vat_sum + 7, 2)


def _bad_inn(d):
    inn = d.supplier.inn
    d.supplier.inn = inn[:9] + str((int(inn[9]) + 1) % 10)


MUTATIONS = {
    "wrong_quantity": ("sum_without_vat", lambda d: setattr(d.lines[0], "qty", d.lines[0].qty + 1)),
    "wrong_price": ("sum_without_vat", lambda d: setattr(d.lines[0], "price", d.lines[0].price + 5)),
    "wrong_vat_amount": ("vat_sum", _wrong_vat),
    "wrong_line_total": ("sum_with_vat",
                         lambda d: setattr(d.lines[0], "sum_with_vat", d.lines[0].sum_with_vat + 10)),
    "wrong_grand_total": ("total_with_vat",
                          lambda d: setattr(d.totals, "sum_with_vat", d.totals.sum_with_vat + 100)),
    "bad_supplier_inn": ("supplier_inn", _bad_inn),
    "short_kpp": ("supplier_kpp", lambda d: setattr(d.supplier, "kpp", "77360100")),
    "missing_number": ("number", lambda d: setattr(d, "number", "")),
    "future_date": ("date", lambda d: setattr(d, "date", "2099-12-31")),
    "missing_vat_rate": ("vat_rate", lambda d: setattr(d.lines[0], "vat_rate", "")),
    "import_no_customs": ("customs_decl", lambda d: setattr(d.lines[0], "country", "КИТАЙ")),
}


def run(docs: int = 500, seed: int = 42, today: date = date(2026, 12, 1)) -> dict:
    rand = random.Random(seed)
    false_positives = 0
    caught = dict.fromkeys(MUTATIONS, 0)
    for _ in range(docs):
        clean = make_document(rand, today)
        false_positives += bool(check_document(clean, today))
        for name, (field, mutate) in MUTATIONS.items():
            broken = clean.model_copy(deep=True)
            mutate(broken)
            caught[name] += any(i.field == field for i in check_document(broken, today))
    return {"docs": docs, "false_positives": false_positives, "caught": caught,
            "total": docs * len(MUTATIONS), "caught_total": sum(caught.values())}


if __name__ == "__main__":
    r = run()
    for name, count in r["caught"].items():
        print(f"{name:20} {count}/{r['docs']}")
    print(f"caught {r['caught_total']}/{r['total']}, false positives {r['false_positives']}/{r['docs']}")
