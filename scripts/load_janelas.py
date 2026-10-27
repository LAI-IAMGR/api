"""Load research-lab/datasets/janelas_dataset.csv into the janelas table.

Usage: uv run python -m scripts.load_janelas [--csv PATH] [--replace]
"""

import argparse
import csv
from datetime import datetime
from pathlib import Path

from psycopg.types.json import Jsonb
from sqlalchemy import delete, func, select

from app.db.session import Base, SessionLocal, engine
from app.models.janela import Janela

DEFAULT_CSV = Path(__file__).resolve().parents[2] / "research-lab" / "datasets" / "janelas_dataset.csv"

INT_COLS = {"janela_id", "session_id", "pontos", "alvo_m", "osm_way", "speed_limit_kmh", "crash_events", "harsh_events"}
FLOAT_COLS = {"dist_m", "duracao_s", "osm_match_frac", "over_limit_frac", "far_over_frac", "avg_speed_kmh", "roughness_index"}
BOOL_COLS = {"completa", "anomaly", "labels_manuais"}
DATETIME_COLS = {"inicio", "fim"}


def to_float(value: str) -> float | None:
    return float(value) if value != "" else None


def parse_value(col: str, value: str):
    if value == "":
        return None
    if col in INT_COLS:
        return int(float(value))
    if col in FLOAT_COLS:
        return float(value)
    if col in BOOL_COLS:
        return value in ("True", "true", "1", "1.0")
    if col in DATETIME_COLS:
        return datetime.fromisoformat(value)
    return value


def parse_row(row: dict[str, str], model_cols: set[str]) -> dict:
    record = {col: parse_value(col, row[col]) for col in model_cols if col != "features"}
    record["features"] = {col: to_float(v) for col, v in row.items() if col.endswith("_median")}
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--replace", action="store_true", help="delete existing rows before loading")
    args = parser.parse_args()

    Base.metadata.create_all(engine)
    model_cols = {c.name for c in Janela.__table__.columns}

    with SessionLocal() as db, args.csv.open(encoding="utf-8", newline="") as f:
        if args.replace:
            db.execute(delete(Janela))
        elif db.scalar(select(func.count()).select_from(Janela)):
            raise SystemExit("janelas table is not empty; use --replace to reload")

        reader = csv.DictReader(f)
        missing = model_cols - {"features"} - set(reader.fieldnames)
        if missing:
            raise SystemExit(f"CSV is missing columns: {sorted(missing)}")

        # COPY streams all rows in one statement; row-by-row INSERTs pay a network round trip each
        cols = [c.name for c in Janela.__table__.columns]
        raw = db.connection().connection.driver_connection
        total = 0
        with raw.cursor() as cur, cur.copy(f"COPY janelas ({', '.join(cols)}) FROM STDIN") as copy:
            for row in reader:
                record = parse_row(row, model_cols)
                record["features"] = Jsonb(record["features"])
                copy.write_row([record[c] for c in cols])
                total += 1
        db.commit()

    print(f"loaded {total} janelas from {args.csv}")


if __name__ == "__main__":
    main()
