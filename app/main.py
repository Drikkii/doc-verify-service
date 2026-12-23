"""HTTP API."""
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response

from .checks import check_document, unique_messages
from .export import build_workbook
from .providers import ProviderError, recognize
from .schema import Document

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("invoice")

MAX_BYTES = 10 * 1024 * 1024
app = FastAPI(title="doc-verify-service", version="0.1.0")


def sniff_mime(data: bytes) -> str | None:
    if data.startswith(b"%PDF"):
        return "application/pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG"):
        return "image/png"
    return None


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "provider": os.getenv("PROVIDER", "gemini")}


@app.post("/extract")
def extract(file: UploadFile) -> dict:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 10 MB")
    mime = sniff_mime(data)
    if mime is None:
        raise HTTPException(415, "Only PDF, JPEG and PNG are supported")
    try:
        result = recognize(data, mime)
    except ProviderError as error:
        raise HTTPException(503, str(error)) from error
    except Exception as error:  # network errors, rate limits, invalid model output
        log.exception("recognition failed")
        raise HTTPException(502, f"Recognition failed: {type(error).__name__}") from error

    documents = []
    for doc in result.extraction.documents:
        issues = check_document(doc)
        documents.append({
            "document": doc.model_dump(),
            "issues": [i.as_dict() for i in issues],
            "messages": unique_messages(issues),
        })
    meta = {
        "provider": result.provider, "model": result.model, "seconds": round(result.seconds, 2),
        "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
    }
    # only metadata goes to the log, never document contents
    log.info("extracted documents=%d %s", len(documents), meta)
    return {"documents": documents, "skipped": result.extraction.skipped, "meta": meta}


@app.post("/export/xlsx")
def export_xlsx(doc: Document) -> Response:
    return Response(
        build_workbook(doc, check_document(doc)),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="invoice.xlsx"'},
    )
