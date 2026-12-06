import csv
import json
from pathlib import Path

from app.modules.extraction.schemas import BillExtraction


def write_level1_csv(output_path: Path, rows: list[tuple[str, BillExtraction]]) -> None:
    """rows: list of (bill_id, extraction), in the exact order they should appear."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["bill_id", "json"])
        for bill_id, bill in rows:
            writer.writerow([bill_id, json.dumps(bill.to_level1_json(), ensure_ascii=False)])


def write_level2_csv(output_path: Path, rows: list[tuple[str, int, str, str]]) -> None:
    """rows: list of (bill_id, question_id, question, answer), in the exact template order."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["bill_id", "question_id", "question", "answer"])
        for bill_id, question_id, question, answer in rows:
            writer.writerow([bill_id, question_id, question, answer])


def upsert_level1_row(output_path: Path, bill_id: str, bill: BillExtraction) -> None:
    """Replaces bill_id's row (if any) and appends it, leaving every other bill's row untouched.
    Used by the single-bill upload flow to keep level1.csv in sync without a full batch re-run."""
    existing: list[tuple[str, str]] = []
    if output_path.exists():
        with open(output_path, newline="", encoding="utf-8") as f:
            existing = [(row["bill_id"], row["json"]) for row in csv.DictReader(f) if row["bill_id"] != bill_id]
    existing.append((bill_id, json.dumps(bill.to_level1_json(), ensure_ascii=False)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["bill_id", "json"])
        writer.writerows(existing)


def upsert_level2_rows(output_path: Path, bill_id: str, qa_rows: list[tuple[str, str, str]]) -> None:
    """Replaces all of bill_id's rows (if any) with qa_rows (question_id, question, answer),
    leaving every other bill's rows untouched. See upsert_level1_row."""
    existing: list[tuple[str, str, str, str]] = []
    if output_path.exists():
        with open(output_path, newline="", encoding="utf-8") as f:
            existing = [
                (row["bill_id"], row["question_id"], row["question"], row["answer"])
                for row in csv.DictReader(f)
                if row["bill_id"] != bill_id
            ]
    existing.extend((bill_id, question_id, question, answer) for question_id, question, answer in qa_rows)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["bill_id", "question_id", "question", "answer"])
        writer.writerows(existing)
