"""CLI batch entry point. Runs the exact same BillProcessingService + QuestionService used
by the FastAPI app over a folder of bills, filling in the level1.csv/level2.csv templates
in place (preserving their column names and row order, per the challenge's CSV format rules).

Usage:
    python scripts/generate_results.py \
        --bills-dir ../../test/bills \
        --level1-template ../../test/csv/level1.csv \
        --level2-template ../../test/csv/level2.csv \
        --output-dir ../output
"""

import argparse
import csv
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

from app.integrations.llm.factory import get_llm_provider  # noqa: E402
from app.modules.export.csv_generator import write_level1_csv, write_level2_csv  # noqa: E402
from app.modules.questions.service import answer_fixed_question  # noqa: E402
from app.services.bill_processing_service import process_bill  # noqa: E402

_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg")


def _find_bill_image(bills_dir: Path, bill_id: str) -> Path:
    for ext in _IMAGE_EXTENSIONS:
        candidate = bills_dir / f"{bill_id}{ext}"
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"No image found for bill_id '{bill_id}' in {bills_dir}")


def _read_level1_template(path: Path) -> list[str]:
    with open(path, newline="", encoding="utf-8") as f:
        return [row["bill_id"] for row in csv.DictReader(f)]


def _read_level2_template(path: Path) -> list[tuple[str, str, str]]:
    """question_id is kept as the template's original string (e.g. "Q1") so it round-trips
    unchanged into the output CSV; callers parse the trailing digits for the calculator lookup."""
    with open(path, newline="", encoding="utf-8") as f:
        return [(row["bill_id"], row["question_id"], row["question"]) for row in csv.DictReader(f)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate level1.csv and level2.csv for a folder of bills.")
    parser.add_argument("--bills-dir", required=True, type=Path)
    parser.add_argument("--level1-template", required=True, type=Path)
    parser.add_argument("--level2-template", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--extraction-mode", default=None, choices=["vision", "ocr"])
    parser.add_argument("--llm-provider", default=None, choices=["anthropic", "gemini"])
    args = parser.parse_args()

    bill_ids = _read_level1_template(args.level1_template)
    question_rows = _read_level2_template(args.level2_template)

    provider = get_llm_provider(args.llm_provider)

    bills_by_id = {}
    level1_rows = []
    for bill_id in bill_ids:
        print(f"[extract] {bill_id} ...", flush=True)
        image_path = _find_bill_image(args.bills_dir, bill_id)
        bill = process_bill(bill_id, image_path, extraction_mode=args.extraction_mode, llm_provider_name=args.llm_provider)
        bills_by_id[bill_id] = bill
        level1_rows.append((bill_id, bill))

    level2_rows = []
    for bill_id, question_id, question_text in question_rows:
        bill = bills_by_id.get(bill_id)
        if bill is None:
            print(f"[warn] no extracted bill for '{bill_id}', re-extracting", flush=True)
            image_path = _find_bill_image(args.bills_dir, bill_id)
            bill = process_bill(bill_id, image_path, extraction_mode=args.extraction_mode, llm_provider_name=args.llm_provider)
            bills_by_id[bill_id] = bill

        print(f"[answer] {bill_id} {question_id} ...", flush=True)
        answer = answer_fixed_question(provider, bill, int(question_id.lstrip("Qq")), question_text)
        level2_rows.append((bill_id, question_id, question_text, answer))

    write_level1_csv(args.output_dir / "level1.csv", level1_rows)
    write_level2_csv(args.output_dir / "level2.csv", level2_rows)
    print(f"Done. Wrote {len(level1_rows)} level1 rows and {len(level2_rows)} level2 rows to {args.output_dir}")


if __name__ == "__main__":
    main()
