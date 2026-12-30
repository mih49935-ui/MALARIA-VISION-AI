"""Idempotently initialize Render PostgreSQL schema (dbo.* tables & indexes) without touching local SQL Server."""
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
SCHEMA_FILE = ROOT_DIR / "database" / "postgres_schema.sql"
sys.path.insert(0, str(BACKEND_DIR))

import psycopg  # noqa: E402
import db  # noqa: E402

PROTECTED_DBS = {"malariaai_db", "malariaai_db_demo", "master", "model", "tempdb", "msdb"}


def init_schema() -> int:
    sql_text = SCHEMA_FILE.read_text(encoding="utf-8")
    with psycopg.connect(db.CONNECTION_STRING, autocommit=False) as conn:
        with conn.cursor() as cur:
            db_name = str(cur.execute("SELECT current_database()").fetchone()[0] or "")
            if db_name.casefold() in PROTECTED_DBS:
                raise RuntimeError(f"Refusing to initialize protected database '{db_name}'.")
            cur.execute(sql_text)
        conn.commit()
    print(f"PostgreSQL schema initialized/verified on database '{db_name}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(init_schema())
