"""Seeded synthetic documents. All names and IDs are invented."""
import random
from datetime import date, timedelta

from app.inn import W10, check_digit
from app.schema import Document, Line, Party, Totals

RATES = {"22%": 0.22, "10%": 0.1, "0%": 0.0}
GOODS = ["Бумага офисная А4", "Картридж лазерный", "Кабель сетевой", "Перчатки рабочие", "Краска белая",
         "Саморезы по дереву", "Лампа светодиодная", "Папка-регистратор", "Скотч упаковочный", "Мыло жидкое"]
FIRMS = ["Ромашка", "Вектор", "Меридиан", "Северный склад", "Альфа-Снаб", "Горизонт"]


def make_inn(rand: random.Random) -> str:
    digits = [rand.randint(1, 9)] + [rand.randint(0, 9) for _ in range(8)]
    return "".join(map(str, digits + [check_digit(digits, W10)]))


def make_document(rand: random.Random, today: date) -> Document:
    lines = []
    for i in range(rand.randint(1, 5)):
        qty, price = rand.randint(1, 20), round(rand.uniform(10, 1000), 2)
        net = round(qty * price, 2)
        rate = rand.choice(list(RATES))
        vat = round(net * RATES[rate], 2)
        lines.append(Line(n=i + 1, name=rand.choice(GOODS), unit="шт", qty=qty, price=price,
                          sum_without_vat=net, vat_rate=rate, vat_sum=vat,
                          sum_with_vat=round(net + vat, 2), country="РОССИЯ"))

    def total(key: str) -> float:
        return round(sum(getattr(x, key) for x in lines), 2)

    def party() -> Party:
        return Party(name=f"ООО «{rand.choice(FIRMS)}»", inn=make_inn(rand), kpp="773601001")

    return Document(
        doc_type="УПД", upd_status="1", number=str(rand.randint(1000, 9999)),
        date=(today - timedelta(days=rand.randrange(60))).isoformat(),
        supplier=party(), buyer=party(), lines=lines,
        totals=Totals(sum_without_vat=total("sum_without_vat"), vat_sum=total("vat_sum"),
                      sum_with_vat=total("sum_with_vat")),
    )
