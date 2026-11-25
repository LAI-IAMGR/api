"""Load research-lab/shared/datasets/previsoes/previsoes_nao_supervisionado.csv (the output of
`python pipeline.py predict` in research-lab/unsupervised_training) into the janelas table.

Usage: uv run python -m scripts.load_janelas [--csv PATH] [--replace]
"""

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

from psycopg.types.json import Jsonb
from sqlalchemy import func, inspect, select
from sqlalchemy.dialects.postgresql import JSONB

from app.db.session import SessionLocal
from app.models.janela import Janela

DEFAULT_CSV = (Path(__file__).resolve().parents[2] / "research-lab" / "shared" / "datasets" / "previsoes"
               / "previsoes_nao_supervisionado.csv")

TABLE = Janela.__table__
# CSV text -> python value, by the column's type in the model
PARSERS = {
    int: lambda v: int(float(v)),
    float: float,
    bool: lambda v: v in ("True", "true", "1", "1.0"),
    datetime: datetime.fromisoformat,
    str: str,
}


def to_float(value: str) -> float | None:
    return float(value) if value != "" else None


def parse_value(col: str, value: str):
    if value == "":
        return None
    col_type = TABLE.columns[col].type
    if isinstance(col_type, JSONB):
        return Jsonb(json.loads(value))
    return PARSERS[col_type.python_type](value)


def parse_row(row: dict[str, str], cols: list[str]) -> dict:
    record = {col: parse_value(col, row[col]) for col in cols if col != "features"}
    record["features"] = Jsonb({col: to_float(v) for col, v in row.items() if col.endswith("_median")})
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--replace", action="store_true", help="replace the existing table")
    args = parser.parse_args()

    cols = [c.name for c in TABLE.columns]

    with SessionLocal() as db, args.csv.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = set(cols) - {"features"} - set(reader.fieldnames)
        if missing:
            raise SystemExit(f"CSV is missing columns: {sorted(missing)}")

        conn = db.connection()
        if not args.replace and inspect(conn).has_table(TABLE.name) and db.scalar(select(func.count()).select_from(Janela)):
            raise SystemExit("janelas table is not empty; use --replace to reload")

        # drop + create instead of DELETE so model changes reach the table; it is all one transaction,
        # so the API keeps serving the old rows until the commit and never sees the table empty
        TABLE.drop(conn, checkfirst=True)
        TABLE.create(conn)

        # COPY streams all rows in one statement; row-by-row INSERTs pay a network round trip each
        raw = conn.connection.driver_connection
        total = 0
        with raw.cursor() as cur, cur.copy(f"COPY janelas ({', '.join(cols)}) FROM STDIN") as copy:
            for row in reader:
                record = parse_row(row, cols)
                copy.write_row([record[c] for c in cols])
                total += 1
        db.commit()

    print(f"loaded {total} janelas from {args.csv}")


if __name__ == "__main__":
    main()
