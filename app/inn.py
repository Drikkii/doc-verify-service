"""Russian tax ID (INN) checksum and KPP format validation."""
import re

W10 = (2, 4, 10, 3, 5, 9, 4, 6, 8)
W11 = (7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
W12 = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)


def check_digit(digits: list[int], weights: tuple[int, ...]) -> int:
    return sum(w * d for w, d in zip(weights, digits)) % 11 % 10


def validate_inn(raw: str) -> tuple[str | None, str | None]:
    """Return (kind, error). kind is 'org' or 'person' when the INN is valid."""
    inn = re.sub(r"\s", "", raw or "")
    if not inn:
        return None, "ИНН не указан"
    if not re.fullmatch(r"[0-9]+", inn):
        return None, "в ИНН должны быть только цифры"
    d = [int(c) for c in inn]
    bad = "не сходится контрольное число ИНН"
    if len(d) == 10:
        return ("org", None) if check_digit(d, W10) == d[9] else (None, bad)
    if len(d) == 12:
        ok = check_digit(d, W11) == d[10] and check_digit(d, W12) == d[11]
        return ("person", None) if ok else (None, bad)
    return None, f"в ИНН {len(d)} цифр, а должно быть 10 или 12"


def validate_kpp(raw: str) -> str | None:
    kpp = re.sub(r"\s", "", raw or "")
    if not kpp or re.fullmatch(r"[0-9]{4}[0-9A-Z]{2}[0-9]{3}", kpp):
        return None
    return "КПП должен состоять из 9 знаков"
