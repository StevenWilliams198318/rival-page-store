"""Compare a finished table with the answer sheet, which was written by reading the pages.

    uv run python -m price_table.compare
"""
import argparse
import csv
import sys
from pathlib import Path

ANSWERS = Path("tests/expected_price_fields.csv")
FACTS = ("price", "in_stock", "pack_size", "members_only")


def differences(table: Path, answers: Path) -> tuple[int, list[str], list[str]]:
    """Rows compared, wrong facts, and facts left blank."""
    def read(path):
        with open(path, newline="", encoding="utf-8") as f:
            return {r["file_name"]: r for r in csv.DictReader(f)}

    expected, rows = read(answers), read(table)
    wrong, blank, compared = [], [], 0
    for name, row in rows.items():
        if name not in expected:
            if any(row[f] for f in FACTS):
                wrong.append(f"{name}: has facts, but the page is an error page")
            continue
        compared += 1
        for fact in FACTS:
            if not row[fact]:
                blank.append(f"{name}: {fact} is blank, should be {expected[name][fact]}")
            elif row[fact] != expected[name][fact]:
                wrong.append(f"{name}: {fact} is {row[fact]}, should be {expected[name][fact]}")
    return compared, wrong, blank


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("table", type=Path, nargs="?",
                        default=Path("price_table/capture-2026-11-16/price_fields.csv"))
    args = parser.parse_args()
    compared, wrong, blank = differences(args.table, ANSWERS)
    print(f"{compared} rows compared with the answer sheet: {len(wrong)} wrong facts, {len(blank)} blank")
    for line in wrong:
        print(f"  WRONG {line}")
    for line in blank:
        print(f"  BLANK {line}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
