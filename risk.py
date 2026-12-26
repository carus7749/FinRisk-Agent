"""Offline, synthetic quarterly liquidity screening."""
import argparse
import sqlite3
import sys
from contextlib import closing
from time import perf_counter
from typing import Literal

from pydantic import BaseModel, NonNegativeInt, computed_field


class Memo(BaseModel, frozen=True, strict=True):
    company: str
    period: str
    current_assets: NonNegativeInt
    current_liabilities: NonNegativeInt

    @computed_field
    @property
    def current_ratio(self) -> float | None:
        if self.current_liabilities == 0:
            return None
        return self.current_assets / self.current_liabilities

    @computed_field
    @property
    def status(self) -> Literal["check_data", "review_required", "no_flag"]:
        if self.current_liabilities == 0:
            return "check_data"
        # Compare source amounts before rounding. Demo threshold only.
        if self.current_assets < self.current_liabilities:
            return "review_required"
        return "no_flag"


def analyze(company: str, period: str) -> Memo:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("""CREATE TABLE statements (
            company TEXT, period TEXT, current_assets INTEGER,
            current_liabilities INTEGER, PRIMARY KEY(company, period))""")
        db.executemany("INSERT INTO statements VALUES (?, ?, ?, ?)", [
            ("A001", "2026Q1", 120, 100),
            ("A001", "2026Q2", 80, 100),
            ("B002", "2026Q2", 90, 0),
        ])
        db.row_factory = sqlite3.Row
        row = db.execute("""SELECT company, period, current_assets, current_liabilities
                            FROM statements WHERE company = ? AND period = ?""",
                         (company, period)).fetchone()
        if row is None:
            raise LookupError("No statement for this company and period")
        return Memo(**dict(row))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("company")
    parser.add_argument("period")
    args = parser.parse_args()
    start = perf_counter()
    try:
        memo = analyze(args.company, args.period)
    except LookupError as exc:
        parser.error(str(exc))
    print(memo.model_dump_json(indent=2))
    print(f"analysis_ms={(perf_counter() - start)*1000:.3f}", file=sys.stderr)
