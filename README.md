# doc-verify-service

A Python API that turns a photo or PDF of a Russian accounting document (UPD, TORG-12, invoice, act)
into structured data and checks it **in code, not by the model**.

## Why
Accountants retype invoices into accounting software by hand. A model can read them, but it can also
misread a digit, so every number is verified and anything doubtful is flagged for a human.

## Pipeline
1. **Extract**: the file goes to a vision model (Gemini by default, Claude optional), answer forced into a Pydantic schema.
2. **Verify**: line arithmetic, VAT, totals, INN checksum, KPP format, dates, customs declaration numbers.
3. **Return**: JSON with issues per line and field, or an Excel file with doubtful cells highlighted.

## Run (Windows PowerShell, Python 3.12+)
```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env      # put your Gemini API key from Google AI Studio into .env
.venv\Scripts\python -m uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs and upload a file to `POST /extract`.

## Test and evaluate
```powershell
.venv\Scripts\python -m pytest              # offline, no key needed
.venv\Scripts\python -m evals.checks_eval   # offline: injected errors vs. checks
.venv\Scripts\python -m evals.make_cases    # draw 30 synthetic invoices with ground truth
.venv\Scripts\python -m evals.extraction_eval --limit 3
```

## Results
| What | Result |
|---|---|
| Errors injected into 500 synthetic documents, caught by checks | 5500 / 5500 |
| False positives on clean documents | 0 / 500 |
| Field accuracy of the model | not measured yet |

The first two rows measure the code checks, not the model. Synthetic images are cleaner than real
photos, so model accuracy on them should be read as an upper bound.

## Data
Use only synthetic documents with the Gemini free tier: Google may use that content to improve its products.
The service has no authentication and is meant to run locally.

## Cost: how to run it for free
- Keep `PROVIDER=gemini`. The `claude` provider is paid.
- Create the API key in Google AI Studio and do **not** enable billing for that project: with billing on, calls are charged.
- The free tier is rate limited. If an evaluation run stops with a `429` error, wait (the daily quota may be used up) or run fewer cases with `--limit`.
- Everything runs locally, so no cloud account or card is needed.
- Free-tier terms can change: check the current Gemini API pricing page before a large run.
