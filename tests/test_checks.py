import random
from datetime import date

from app.checks import check_document
from app.inn import validate_inn, validate_kpp
from app.schema import Document, Line, Totals
from evals import checks_eval
from evals.synthetic import make_document

TODAY = date(2026, 12, 1)


def good() -> Document:
    return make_document(random.Random(1), TODAY)


def test_inn():
    assert validate_inn("7707083893") == ("org", None)
    assert validate_inn("7707083894")[1]
    assert validate_inn("")[1]
    assert validate_inn("77О7083893")[1]  # letter O instead of zero


def test_kpp():
    assert validate_kpp("773601001") is None
    assert validate_kpp("") is None
    assert validate_kpp("77360100")


def test_clean_document_has_no_issues():
    assert check_document(good(), TODAY) == []


def test_service_with_amount_only_is_fine():
    doc = good()
    doc.lines = [Line(n=1, kind="услуга", name="Доставка", sum_without_vat=500,
                      vat_rate="без НДС", sum_with_vat=500)]
    doc.totals = Totals(sum_without_vat=500, sum_with_vat=500)
    assert check_document(doc, TODAY) == []


def test_doubtful_fields_are_reported():
    doc = good()
    doc.lines[0].doubtful, doc.lines[0].note = ["qty"], "1 или 7"
    assert any("1 или 7" in i.message for i in check_document(doc, TODAY))


def test_bad_date():
    doc = good()
    doc.date = "2026-13-45"
    assert [i.field for i in check_document(doc, TODAY)] == ["date"]


def test_all_injected_errors_are_caught():
    result = checks_eval.run(docs=100)
    assert result["false_positives"] == 0
    assert result["caught_total"] == result["total"]
