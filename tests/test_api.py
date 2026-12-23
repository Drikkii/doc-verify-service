from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app import main
from app.providers import ProviderError, Result
from app.schema import Extraction
from evals.extraction_eval import compare
from tests.test_checks import good

client = TestClient(main.app)
JPEG = b"\xff\xd8\xff" + b"0" * 10


def upload(data: bytes):
    return client.post("/extract", files={"file": ("a.jpg", data)})


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_rejects_unknown_and_oversized_files():
    assert upload(b"hello").status_code == 415
    assert upload(JPEG + b"0" * main.MAX_BYTES).status_code == 413


def test_extract(monkeypatch):
    fake = Result(Extraction(documents=[good()]), "fake", "fake", 0.1)
    monkeypatch.setattr(main, "recognize", lambda data, mime: fake)
    body = upload(JPEG).json()
    assert body["documents"][0]["document"]["doc_type"] == "УПД"
    assert body["meta"]["provider"] == "fake"


def test_missing_key(monkeypatch):
    def fail(data, mime):
        raise ProviderError("GEMINI_API_KEY is not set")

    monkeypatch.setattr(main, "recognize", fail)
    assert upload(JPEG).status_code == 503


def test_xlsx_keeps_formulas_as_text():
    doc = good()
    doc.lines[0].name = "=HYPERLINK(\"http://example.com\")"
    response = client.post("/export/xlsx", json=doc.model_dump())
    cell = load_workbook(BytesIO(response.content))["Строки"]["C2"]
    assert cell.data_type == "s"


def test_compare_counts_wrong_fields():
    expected, got = good(), good()
    got.number = "0"
    assert compare(expected, got)[1] == ["number"]
