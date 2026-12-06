# CLAUDE.md

Guidance for Claude Code (or any future session) working in this repository.

## What this is

10Pearls App Challenge 001 — "Utility Bill Decoder". Extracts structured data from KE/LESCO/IESCO electricity bill images, answers 12 fixed questions (+ free-form) about them, and generates `output/level1.csv` + `output/level2.csv` for the 10 test bills. Full task spec, exact schema, and submission rules are in [README.md](README.md) — read that first for *what* to build; this file is about *how the code is organized* and *how to run things*.

Deadline: 2026-12-06 11:59 PM PKT (today).

## Repo layout

```
backend/     Python 3.14 + FastAPI
frontend/    React + TypeScript + Vite + Tailwind
output/      generated level1.csv / level2.csv (never hand-edit)
../train/, ../test/   bill images + CSV templates (one level above `code/`, outside this repo)
```

## Commands

Backend (run from `backend/`, with `.venv` activated — `.venv\Scripts\Activate.ps1` on PowerShell):
```
pip install -r requirements.txt
uvicorn app.main:app --reload --reload-dir app --port 8000
python scripts/generate_results.py --bills-dir ../../test/bills --level1-template ../../test/csv/level1.csv --level2-template ../../test/csv/level2.csv --output-dir ../output
```
(`train/`/`test/` are two levels up from `backend/` — one above `code/` — not one; `../test/...` from `backend/` resolves into `code/test/`, which doesn't exist. `output/` is `code/output/` — one level up from `backend/`.)

**Always pass `--reload-dir app`** (never bare `--reload`). Every upload writes `backend/data/processed/<bill_id>/*.json`; without `--reload-dir` uvicorn watches the whole `backend/` tree by default, so those writes look like a code change and it restarts mid-request — killing the in-flight upload/process call. Restricting the watch to `app/` (the only folder with actual source) fixes it.

Frontend (run from `frontend/`):
```
npm install
npm run dev      # http://localhost:5173, proxies /api -> localhost:8000
npm run build    # tsc -b && vite build — use this to catch type errors after edits
```

There is no test suite yet — verification is: run `generate_results.py` against the training bills and eyeball the output against the guide's worked example (KESC_0008: tax % ≈ 16.6%, 2 months over 200 units), or the calculator functions directly (see `app/modules/questions/calculator.py`).

## Architecture — the one rule that matters

**The LLM extracts and phrases; deterministic Python code calculates and validates.** Never let the LLM compute a number for Level 2 answers — it only phrases facts that `app/modules/questions/calculator.py` already computed. This is a hard requirement from the challenge guide (numerical accuracy is graded) and from the user.

Everything else follows from two switches, both in `backend/.env`:
- `LLM_PROVIDER` = `anthropic` | `gemini` — resolved once, in `app/integrations/llm/factory.py`. **Nothing outside `app/integrations/llm/` should import `anthropic` or `google.genai` directly** — go through `get_llm_provider()`.
- `EXTRACTION_MODE` = `vision` | `ocr` — resolved in `app/modules/extraction/service.py::extract_bill()`, the single entry point for turning an image into a `BillExtraction`.

The API (`app/api/routes/*.py`) and the CLI (`scripts/generate_results.py`) **must** call the exact same service functions (`app/services/bill_processing_service.py::process_bill`, `app/modules/questions/service.py::answer_fixed_question`) — this is a hard submission requirement, not a style preference. If you add a new processing step, add it to the shared service, not to a route handler.

## Key files when extending this

- `app/modules/extraction/schemas.py` — the exact Level 1 JSON shape. `BillExtraction.to_level1_json()` is what actually gets written to `level1.csv`; it excludes internal-only fields (currently `history`, used for Level 2 calculations but not part of the submitted schema).
- `app/modules/extraction/prompts.py` — the one extraction prompt shared by both vision and OCR modes. Keep it in sync with `schemas.py` if the schema changes.
- `app/modules/questions/calculator.py` — one function per fixed question (`QUESTION_CALCULATORS[1..12]`), each returning `{"available": bool, ...facts}`. A `False` `available` must propagate to an honest "not enough information" answer, never a guess.
- `app/modules/export/csv_generator.py` — must keep producing single-line JSON per row with doubled inner quotes, UTF-8, matching the templates' column names/row order exactly. Don't change this casually; it's graded.

## Environment notes

- Python 3.14 / Node 24 are in use here. Several pinned versions in `requirements.txt` had to be bumped up from an earlier draft because Python 3.14 has no prebuilt wheels for older `numpy`/`pydantic-core`/etc. on this Windows machine (no MSVC/Rust toolchain available to build from source). If `pip install -r requirements.txt` ever fails with a compiler/linker error, the fix is almost always "bump that package to a version with a 3.14 wheel," not "install build tools."
- `anthropic==2.17.0` and `google-genai==3.7.0` are major-version-newer than what's typically documented online; their APIs were verified directly against this repo's `anthropic_provider.py`/`gemini_provider.py` usage (`client.messages.create`, `genai.Client`, `types.Part.from_bytes`, `types.GenerateContentConfig` all confirmed present).
- No real API key has been used yet to run the pipeline end-to-end against the training bills — that's the next concrete step (plan's "calibration" phase). Needs `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` in `backend/.env` (copy from `.env.example`, never commit the real file).
- Not a git repo yet (`git init` not run) — ask before initializing or making destructive changes.
