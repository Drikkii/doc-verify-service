"""Draw synthetic invoices as images with ground-truth JSON next to each one."""
import argparse
import random
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .synthetic import make_document

CASES = Path(__file__).parent / "cases"
FONTS = ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/System/Library/Fonts/Supplemental/Arial.ttf"]
COLUMNS = [("№", 40), ("Наименование", 420), ("Ед.", 70), ("Кол-во", 110), ("Цена", 140),
           ("Без НДС", 170), ("Ставка", 100), ("НДС", 150), ("С НДС", 180)]


def font(size: int):
    for path in FONTS:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    raise SystemExit("No font with Cyrillic found: add your .ttf path to FONTS")


def draw(doc) -> Image.Image:
    width = sum(w for _, w in COLUMNS) + 120
    img = Image.new("L", (width, 560 + 48 * len(doc.lines)), 255)
    d = ImageDraw.Draw(img)
    big, normal = font(30), font(22)
    day = date.fromisoformat(doc.date).strftime("%d.%m.%Y")
    d.text((60, 40), f"Универсальный передаточный документ № {doc.number} от {day}", font=big, fill=0)
    d.text((60, 90), "Статус: 1", font=normal, fill=0)
    y = 140
    for label, p in (("Продавец", doc.supplier), ("Покупатель", doc.buyer)):
        d.text((60, y), f"{label}: {p.name}, ИНН/КПП {p.inn}/{p.kpp}", font=normal, fill=0)
        y += 40

    def row(values, top):
        x = 60
        for value, (_, w) in zip(values, COLUMNS):
            d.rectangle([x, top, x + w, top + 48], outline=0)
            d.text((x + 8, top + 12), str(value), font=normal, fill=0)
            x += w

    y += 30
    row([c for c, _ in COLUMNS], y)
    for line in doc.lines:
        y += 48
        row([line.n, line.name, line.unit, f"{line.qty:g}", f"{line.price:.2f}", f"{line.sum_without_vat:.2f}",
             line.vat_rate, f"{line.vat_sum:.2f}", f"{line.sum_with_vat:.2f}"], y)
    t = doc.totals
    d.text((60, y + 80), f"Всего без НДС: {t.sum_without_vat:.2f}   НДС: {t.vat_sum:.2f}   "
                         f"Всего с НДС: {t.sum_with_vat:.2f}", font=normal, fill=0)
    d.text((60, y + 130), "Страна происхождения товаров: РОССИЯ", font=normal, fill=0)
    return img


def degrade(img: Image.Image, rand: random.Random) -> Image.Image:
    """Make the page look more like a phone photo."""
    img = img.rotate(rand.uniform(-2.5, 2.5), expand=True, fillcolor=200, resample=Image.BICUBIC)
    return img.filter(ImageFilter.GaussianBlur(rand.uniform(0.3, 1.1)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=30)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    rand = random.Random(args.seed)
    CASES.mkdir(exist_ok=True)
    for i in range(args.count):
        doc = make_document(rand, date.today())
        degrade(draw(doc), rand).save(CASES / f"case_{i:03}.jpg", quality=rand.randint(55, 90))
        (CASES / f"case_{i:03}.expected.json").write_text(doc.model_dump_json(indent=2), encoding="utf-8")
    print(f"{args.count} cases written to {CASES}")


if __name__ == "__main__":
    main()
