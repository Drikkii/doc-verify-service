"""Field-level accuracy of the model against the generated cases."""
import argparse
import time
from collections import Counter

from dotenv import load_dotenv

from app.providers import recognize
from app.schema import Document

from .make_cases import CASES

LINE_KEYS = ("qty", "price", "sum_without_vat", "vat_rate", "vat_sum", "sum_with_vat")


def fields(doc: Document) -> dict:
    out = {
        "number": doc.number, "date": doc.date, "supplier_inn": doc.supplier.inn,
        "buyer_inn": doc.buyer.inn, "total_with_vat": doc.totals.sum_with_vat,
        "line_count": len(doc.lines),
    }
    for i, line in enumerate(doc.lines):
        out.update({f"line{i + 1}.{k}": getattr(line, k) for k in LINE_KEYS})
    return out


def same(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < 0.011
    return a == b


def compare(expected: Document, got: Document) -> tuple[int, list[str]]:
    """Return (number of fields, names of the wrong ones)."""
    e, g = fields(expected), fields(got)
    return len(e), [k for k, v in e.items() if not same(v, g.get(k))]


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="run only the first N cases")
    parser.add_argument("--pause", type=float, default=7, help="seconds between calls (free tier limits)")
    args = parser.parse_args()
    cases = sorted(CASES.glob("case_*.jpg"))
    cases = cases[: args.limit] if args.limit else cases
    if not cases:
        raise SystemExit("No cases. Run: python -m evals.make_cases")

    total = wrong = done = failed = 0
    seconds, by_field = 0.0, Counter()
    for n, path in enumerate(cases):
        if n:
            time.sleep(args.pause)
        expected = Document.model_validate_json(path.with_suffix(".expected.json").read_text("utf-8"))
        try:
            result = recognize(path.read_bytes(), "image/jpeg")
        except Exception as error:
            failed += 1
            print(f"{path.name}: failed, {type(error).__name__}: {str(error)[:200]}")
            continue
        docs = result.extraction.documents
        count, misses = compare(expected, docs[0] if docs else Document())
        total, wrong, done = total + count, wrong + len(misses), done + 1
        seconds += result.seconds
        by_field.update(m.split(".")[-1] for m in misses)
        print(f"{path.name}: {count - len(misses)}/{count} {' '.join(misses)}")

    if done:
        print(f"\nDocuments: {done}, failed calls: {failed}")
        print(f"Field accuracy: {total - wrong}/{total} ({100 * (total - wrong) / total:.1f}%)")
        print(f"Average time: {seconds / done:.1f} s")
        print(f"Errors by field: {dict(by_field.most_common())}")


if __name__ == "__main__":
    main()
