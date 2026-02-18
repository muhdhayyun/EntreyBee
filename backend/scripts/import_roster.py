import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Iterator

from openpyxl import load_workbook

from app.db import get_connection, init_db


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def iter_csv_rows(file_path: Path) -> Iterator[dict[str, str | None]]:
    with file_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required_columns = {"event_id", "student_id"}
        if not required_columns.issubset(set(reader.fieldnames or [])):
            raise ValueError("CSV must contain columns: event_id, student_id (name optional)")
        for row in reader:
            yield row


def iter_excel_rows(file_path: Path) -> Iterator[dict[str, str | None]]:
    workbook = load_workbook(filename=file_path, read_only=True, data_only=True)
    try:
        sheet = workbook.active

        rows = sheet.iter_rows(values_only=True)
        headers = next(rows, None)
        if not headers:
            raise ValueError("Excel file is empty")

        normalized_headers = [str(h).strip() if h is not None else "" for h in headers]
        required_columns = {"event_id", "student_id"}
        if not required_columns.issubset(set(normalized_headers)):
            raise ValueError("Excel must contain columns: event_id, student_id (name optional)")

        for values in rows:
            row = {
                normalized_headers[idx]: (str(value).strip() if value is not None else "")
                for idx, value in enumerate(values)
                if idx < len(normalized_headers) and normalized_headers[idx]
            }
            yield row
    finally:
        workbook.close()


def row_iterator(file_path: Path) -> Iterator[dict[str, str | None]]:
    ext = file_path.suffix.lower()
    if ext == ".csv":
        return iter_csv_rows(file_path)
    if ext == ".xlsx":
        return iter_excel_rows(file_path)
    raise ValueError("Unsupported file type. Use .csv or .xlsx")


def main() -> None:
    parser = argparse.ArgumentParser(description="Import roster file into EntryBee SQLite DB")
    parser.add_argument(
        "--file",
        required=True,
        help="Path to roster file (.csv or .xlsx). Must include event_id and student_id columns.",
    )
    args = parser.parse_args()

    file_path = Path(args.file)
    if not file_path.exists():
        raise FileNotFoundError(f"Roster file not found: {file_path}")

    init_db()
    conn = get_connection()
    cur = conn.cursor()
    imported = 0

    for row in row_iterator(file_path):
        event_id = (row.get("event_id") or "").strip()
        student_id = (row.get("student_id") or "").strip()
        name = (row.get("name") or "").strip() or None
        if not event_id or not student_id:
            continue

        cur.execute(
            """
            INSERT OR IGNORE INTO events (event_id, name, created_at)
            VALUES (?, ?, ?)
            """,
            (event_id, event_id, utc_now()),
        )
        try:
            cur.execute(
                """
                INSERT INTO roster (event_id, student_id, name)
                VALUES (?, ?, ?)
                ON CONFLICT(event_id, student_id) DO UPDATE SET
                  name = excluded.name
                """,
                (event_id, student_id, name),
            )
            imported += 1
        except sqlite3.Error as exc:
            print(f"Skipping row due to DB error: {exc}")

    conn.commit()
    conn.close()
    print(f"Imported {imported} roster rows from {file_path}")


if __name__ == "__main__":
    main()
