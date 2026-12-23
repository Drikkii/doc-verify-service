"""Strict schema of a recognised document. The model must answer in exactly this shape."""
from typing import Literal

from pydantic import BaseModel, Field

DocType = Literal["УПД", "ТОРГ-12", "Счёт-фактура", "Товарная накладная", "Акт", "Другое"]
VatRate = Literal["22%", "20%", "10%", "7%", "5%", "0%", "без НДС", ""]


class Party(BaseModel):
    name: str = ""
    inn: str = Field("", description="Только цифры, пустая строка если не видно")
    kpp: str = ""
    address: str = ""


class Line(BaseModel):
    n: int
    kind: Literal["товар", "услуга"] = "товар"
    name: str = ""
    code: str = ""
    unit: str = ""
    qty: float | None = None
    price: float | None = Field(None, description="Цена за единицу без НДС")
    sum_without_vat: float | None = None
    vat_rate: VatRate = ""
    vat_sum: float | None = None
    sum_with_vat: float | None = None
    country: str = ""
    country_code: str = ""
    customs_decl: str = ""
    doubtful: list[str] = Field(default_factory=list, description="Поля, прочитанные неуверенно")
    note: str = ""


class Totals(BaseModel):
    sum_without_vat: float | None = None
    vat_sum: float | None = None
    sum_with_vat: float | None = None


class Document(BaseModel):
    doc_type: DocType = "Другое"
    upd_status: Literal["1", "2", ""] = ""
    number: str = ""
    date: str = Field("", description="ГГГГ-ММ-ДД, пустая строка если не видно")
    supplier: Party = Field(default_factory=Party)
    buyer: Party = Field(default_factory=Party)
    lines: list[Line] = Field(default_factory=list)
    totals: Totals = Field(default_factory=Totals)
    doubtful: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class Extraction(BaseModel):
    documents: list[Document]
    skipped: list[str] = Field(default_factory=list)
