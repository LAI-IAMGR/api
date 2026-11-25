"""Write the API's OpenAPI description to openapi.json, for the front end to generate its types or client from.

Run it again after changing a route or a schema. It does not connect to the database, but importing the app reads
the settings, so it needs the same .env as the API.

Usage: uv run python -m scripts.export_openapi [--out PATH]
"""

import argparse
import json
from pathlib import Path

from app.main import app

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "openapi.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    # the same document FastAPI serves at /openapi.json, so the file and the running API never describe different
    # things as long as the file is regenerated after a change
    args.out.write_text(json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
