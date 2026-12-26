"""Load exports into an in-memory SQLite database. Bad input stops the run instead of passing a test."""
import csv
import re
import sqlite3
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .dates import add_business_days, business_date

# column: (type, required)
TABLES = {
    "cash": {"txn_id": ("id", 1), "member_id": ("text", 1), "branch": ("text", 1), "date": ("date", 1),
             "direction": ("in|out", 1), "amount": ("money", 1)},
    "ctr": {"ctr_id": ("id", 1), "member_id": ("text", 1), "business_date": ("date", 1),
            "direction": ("in|out", 1), "filed_date": ("date", 1)},
    "sar_cases": {"case_id": ("id", 1), "detected_date": ("date", 1), "suspect_known": ("0|1", 1),
                  "decision": ("file|no_file", 1), "filed_date": ("date", 0)},
    "eft_claims": {"claim_id": ("id", 1), "member_id": ("text", 1), "received": ("date", 1), "amount": ("money", 1),
                   "unauthorized": ("0|1", 1), "new_account": ("0|1", 1), "pos": ("0|1", 1), "foreign_txn": ("0|1", 1),
                   "credit_date": ("date", 0), "credit_amount": ("money", 0), "determined": ("date", 0),
                   "error_found": ("0|1", 0), "corrected": ("date", 0), "reported": ("date", 0)},
    "incidents": {"incident_id": ("id", 1), "reportable": ("0|1", 1), "believed_at": ("datetime", 1),
                  "notified_at": ("datetime", 0)},
    "board_reports": {"report_id": ("id", 1), "topic": ("text", 1), "presented": ("date", 1)},
}


class DataError(ValueError):
    pass


def _convert(value, kind, required, as_of):
    value = (value or "").strip()
    if not value:
        if required:
            raise ValueError("is blank")
        return None
    if kind in ("date", "datetime"):
        if kind == "date":
            value = date.fromisoformat(value).isoformat()
        else:
            value = datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M:%S")
        if value[:10] > as_of:
            raise ValueError(f"is after the testing date: {value}")
        return value
    if kind == "money":  # stored as whole cents, so $10,000.00 and $10,000.01 are never confused
        cents = Decimal(value) * 100
        if cents != int(cents) or cents < 0:
            raise ValueError(f"is not a valid amount: {value}")
        return int(cents)
    if "|" in kind:
        if value not in kind.split("|"):
            raise ValueError(f"must be one of {kind}: {value}")
        return int(value) if kind == "0|1" else value
    return value


def _sections(text):
    """Yield (citation, word count) for each '## heading' section with a 'Covers:' line."""
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        body = block.partition("\n")[2]
        covers = re.search(r"^Covers: *(.+)$", body, flags=re.M)
        if covers:
            words = len(re.sub(r"^Covers:.*$", "", body, flags=re.M).split())
            for citation in covers[1].split(","):
                yield citation.strip(), words


def load(folder, catalog, as_of):
    db = sqlite3.connect(":memory:")
    try:
        return _fill(db, Path(folder), catalog, as_of)
    except BaseException:
        db.close()
        raise


def _fill(db, folder, catalog, as_of):
    db.row_factory = sqlite3.Row
    day = date.fromisoformat
    db.create_function("add_bd", 2, lambda d, n: d and add_business_days(day(d), n).isoformat(), deterministic=True)
    db.create_function("biz_date", 1, lambda d: d and business_date(day(d)).isoformat(), deterministic=True)

    for table, columns in TABLES.items():
        path = folder / f"{table}.csv"
        if not path.exists():
            raise DataError(f"missing file: {path}")
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = set(columns) - set(reader.fieldnames or [])
            if missing:
                raise DataError(f"{path.name}: missing columns {sorted(missing)}")
            rows, seen = [], set()
            for line, raw in enumerate(reader, 2):
                row = []
                for name, (kind, required) in columns.items():
                    try:
                        row.append(_convert(raw[name], kind, required, as_of))
                    except (ValueError, InvalidOperation) as e:
                        raise DataError(f"{path.name} line {line}: {name} {e}") from None
                if row[0] in seen:
                    raise DataError(f"{path.name} line {line}: duplicate {row[0]}")
                seen.add(row[0])
                rows.append(row)
        db.execute(f"CREATE TABLE {table} ({', '.join(columns)})")
        db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(columns))})", rows)

    db.execute("CREATE TABLE doc_elements (document, citation, summary, words)")
    for name, elements in catalog["document_elements"].items():
        path = folder / "documents" / f"{name}.md"
        if not path.exists():
            raise DataError(f"missing file: {path}")
        found = {}
        for citation, words in _sections(path.read_text(encoding="utf-8")):
            found[citation] = max(words, found.get(citation, 0))
        db.executemany("INSERT INTO doc_elements VALUES (?,?,?,?)",
                       [(name, c, s, found.get(c)) for c, s in elements.items()])
    db.execute("CREATE TABLE settings AS SELECT ? AS as_of", (as_of,))
    return db
