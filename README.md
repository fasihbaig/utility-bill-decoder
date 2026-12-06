# Challenge 001 – Utility Bill Decoder

10Pearls App Challenge, Challenge 001. An AI-powered app that reads a K-Electric (KE), LESCO or IESCO electricity bill — scanned image, screenshot or photo, sometimes tilted or partly in Urdu — and (1) extracts its non-identifying billing details into a fixed JSON schema, (2) answers plain-English questions about it, and (3) exposes both through a working UI. The same extraction/answering logic drives both the CSV generation and the app.

**Deadline:** Sunday 2026-12-06, 11:59 PM PKT.

## Setup

**Runtime versions used:** Python 3.14.6, Node.js v24.22.0.

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
copy .env.example .env          # then fill in your API key(s)
```

Fill in `.env`: set `LLM_PROVIDER` to `anthropic` or `gemini`, and the matching API key (`ANTHROPIC_API_KEY` or `GEMINI_API_KEY`). Set `EXTRACTION_MODE` to `vision` (send the bill image straight to the LLM) or `ocr` (local OCR text → LLM). `OCR_ENGINE=tesseract` requires the [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) binary installed separately (set `TESSERACT_CMD` to its path on Windows if it's not on `PATH`).

Start the API:

```bash
cd backend
uvicorn app.main:app --reload --reload-dir app --port 8000
```

(`--reload-dir app` keeps the file watcher scoped to source code; without it, uvicorn watches the whole `backend/` tree by default, including `data/processed/` where every processed bill writes JSON files — which looks like a code change and restarts the server mid-request.)

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Opens on `http://localhost:5173`, proxying `/api/*` to the backend on port 8000.

### Generate level1.csv / level2.csv for a folder of bills

Run from `backend/`, with `.venv` activated:

```bash
python scripts/generate_results.py \
  --bills-dir ../../test/bills \
  --level1-template ../../test/csv/level1.csv \
  --level2-template ../../test/csv/level2.csv \
  --output-dir ../output
```

This writes `output/level1.csv` and `output/level2.csv` in `code/output/`. The same action is available from the app itself via the "Generate results" panel (calls `POST /api/exports/generate` with the same parameters), which runs the identical code path.

## Task

### Level 1 — Extraction

One JSON object per bill, written to `output/level1.csv` (columns: `bill_id,json`). Every field must be present, using `null` for anything not printed/legible/grey-boxed — a correct `null` scores as correct, never guess. `bill_id` is the image filename without extension (e.g. `KESC_0002` → `bills/KESC_0002.png`); note K-Electric files are named `KESC_*` but the JSON `provider` value must be `"KE"`.

Schema:

```json
{
  "provider": "KE | LESCO | IESCO",
  "tariff": "string",
  "sanctioned_load_kw": "number",
  "bill_month": "YYYY-MM",
  "reading_date": "YYYY-MM-DD",
  "issue_date": "YYYY-MM-DD",
  "due_date": "YYYY-MM-DD",
  "previous_reading": "number",
  "current_reading": "number",
  "units_consumed": "number",
  "charges": [
    { "type": "energy | fixed | fpa | quarterly_adjustment | surcharge | meter_rent | subsidy | other", "amount": "number" }
  ],
  "total_charges": "number",
  "taxes": [
    { "type": "gst | electricity_duty | income_tax | municipal_tax | other_tax", "amount": "number" }
  ],
  "total_taxes": "number",
  "current_bill": "number",
  "arrears": "number",
  "payable_within_due_date": "number",
  "payable_after_due_date": "number"
}
```

Key rules:
- Extract values exactly as printed — don't recalculate, round, or correct bill amounts.
- Amounts are plain numbers in PKR: strip currency labels/commas (`Rs. 19,964` → `19964`); credits/subsidies are negative (`38209CR` → `-38209`).
- Dates: `22nd Sep 2026` → `2026-09-22`; `MAR 2026` → `2026-03`.
- Classify charges/taxes by the **section** a line appears in, not its label text.
- No personal identifiers anywhere: no names, addresses, CNIC, account/reference/consumer/meter numbers.
- `[]` for empty charge/tax lists; if only a combined tax figure is printed, taxes = `[]` and the figure goes in `total_taxes`.

### Level 2 — Questions

12 fixed questions per bill (same for all 10 test bills → 120 rows), written to `output/level2.csv` (columns: `bill_id,question_id,question,answer`), answered in plain English using **only** the bill's own data:

1. Is this a net-metered (solar) connection or a standard connection? How did you tell?
2. Which month in the last 12 months had the highest units consumed?
3. How much fuel adjustment am I being charged (shown as FPA or FCA on the bill), and for which month?
4. If I don't pay on time, what late payment surcharges will be added?
5. Am I consuming more units than in the same month last year?
6. What are my average monthly units consumed, and how does this month compare?
7. How many more units do I consume in summer (June–August) than in winter (December–February)?
8. Looking at the payments for the 12 months shown on the bill, have I been paying every bill?
9. Have my units consumed gone up or down over the last 3 months?
10. Based on the 12-month trend, how many units should I expect to consume next month?
11. If I wanted to spread my electricity cost evenly across the year, how much should I set aside each month?
12. If I consume the same units as last month, what would my bill be roughly?

Rules: get the numbers right (use code for calculations, not LLM arithmetic); label estimates and explain how they were derived; state the interpretation used when a question is ambiguous; say so explicitly when the bill doesn't provide enough information, instead of guessing; answer in English even where the bill is partly in Urdu; no personal identifiers.

### The app

- Upload a bill and see the image on screen.
- View extracted Level 1 details (summary, dates, readings, charge/tax tables, consumption history).
- Ask a question and get a Level-2-style answer, grounded only in the bill's data.
- Generate `level1.csv`/`level2.csv` for a folder of bills from the UI (same code path as the CLI).
- Clear error states for unreadable images, missing API keys, and model errors (surfaced from the API).

## Data

```
../train/bills/   5 training bills, no answers (IESCO_0004.jpg, KESC_0004.png, KESC_0008.png, LESCO_0005.png, LESCO_0006.png)
../test/bills/    10 test bills to be scored (IESCO_0002/0003/0005, KESC_0002/0003/0005/0006, LESCO_0001/0002/0008)
../test/csv/      level1.csv (10 rows, json empty) and level2.csv (120 rows, answer empty) — templates filled in-place
```

## Rules and constraints

- Any LLM/provider and any AI coding assistant is allowed; local OCR (Tesseract, PaddleOCR) is allowed.
- **Prohibited:** ready-made invoice/receipt extraction services (Azure prebuilt-invoice, Textract AnalyzeExpense, Mindee). None used here.
- Both CSVs are code-generated only via `scripts/generate_results.py` or the app's export panel — never hand-edited.

## Architecture

The LLM interprets the bill image/text, but deterministic application code owns all Level 2 calculations and arithmetic validation, to avoid hallucinated numbers.

```
backend/
├── app/
│   ├── main.py                      FastAPI app, CORS, router wiring
│   ├── api/routes/                  bills.py, questions.py, exports.py — thin controllers only
│   ├── services/
│   │   └── bill_processing_service.py   shared orchestrator: preprocess → extract → validate → persist
│   ├── modules/
│   │   ├── upload/                  file validation, save to disk
│   │   ├── preprocessing/           OpenCV deskew/denoise/contrast
│   │   ├── ocr/                     Tesseract (default) / PaddleOCR engines, behind one interface
│   │   ├── extraction/              Level 1 Pydantic schema, prompts, vision_extractor, ocr_extractor, service
│   │   ├── validation/              arithmetic/business consistency checks (flags, never auto-corrects)
│   │   ├── questions/                calculator.py (12 deterministic fact functions) + service.py (LLM phrasing)
│   │   └── export/                  csv_generator.py — exact level1.csv/level2.csv format
│   ├── integrations/llm/            base.py interface + anthropic_provider.py + gemini_provider.py + factory.py
│   └── config/settings.py           reads .env; LLM_PROVIDER / EXTRACTION_MODE / OCR_ENGINE switches
├── scripts/generate_results.py      CLI batch entry point — calls the exact same services as the API
└── data/                            uploads/, processed/{bill_id}/ (ocr.json, extraction.json, validation.json, bill.json, questions.json)

frontend/
└── src/
    ├── lib/api.ts                   typed API client
    ├── components/                  UploadPanel, BillDetails, QAPanel, ExportPanel
    └── App.tsx
```

`scripts/generate_results.py` and `POST /api/exports/generate` both call `bill_processing_service.process_bill()` and `questions/service.answer_fixed_question()` — the same code either way, as required.

Extraction and provider are both switchable without touching business logic: `EXTRACTION_MODE=vision|ocr` and `LLM_PROVIDER=anthropic|gemini` in `.env` (or per-request overrides in the API), so both approaches can be benchmarked against the training bills before picking a default.

## AI usage

- **LLM APIs used:** Anthropic (`claude-sonnet-4-5` by default, configurable) and Google Gemini (`gemini-2.5-flash` by default, configurable) — selectable via `LLM_PROVIDER` in `.env`. Used for: Level 1 structured extraction (vision or OCR-text mode) and Level 2 answer phrasing (on top of deterministically calculated facts).
- **OCR:** Tesseract (via `pytesseract`), used only when `EXTRACTION_MODE=ocr`. PaddleOCR supported behind the same interface (`OCR_ENGINE=paddleocr`) but not installed by default (heavier dependency).
- **Ready-made invoice extraction services:** none.
- **AI coding tools used to write this code:** Claude Code.

## Known limitations

- The 12 training/test bills' consumption/payment history table (used by questions 2, 5–11) is extracted by the LLM into a `history` field; if a bill doesn't print that table, the affected answers explicitly say the information isn't available rather than guessing.
- `next_bill_estimate` (Q12) uses a simple effective-rate method (this month's total bill ÷ this month's units, applied to last month's units) — labelled as an estimate, not a tariff-accurate recalculation, per the guide's "no outside tariff/rate info" rule.
- Both extraction modes (vision vs OCR+LLM) and both LLM providers are implemented and switchable, but haven't yet been benchmarked against all 5 training bills to pick a final default — see the plan's calibration step.

## Status

Backend (extraction, validation, question-answering, CSV export, FastAPI routes) and frontend (upload, bill details, Q&A, export panel) are implemented and build/import cleanly. Not yet calibrated against the training bills or run end-to-end with a real API key — needs an `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` to do so.
