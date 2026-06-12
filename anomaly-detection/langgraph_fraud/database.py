from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "fraud_static.db"

ALLOWED_TABLES = {"transactions", "personas"}
BLOCKED_SQL = {
    "insert",
    "update",
    "delete",
    "drop",
    "alter",
    "create",
    "replace",
    "attach",
    "detach",
    "pragma",
}


def connect():
    if not DB_PATH.exists():
        from scripts.build_static_db import build_static_db

        build_static_db()
    return sqlite3.connect(DB_PATH)


def fetch_one(query: str, params: tuple = ()) -> dict | None:
    with connect() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(query, params).fetchone()
        return dict(row) if row else None


def fetch_all(query: str, params: tuple = ()) -> list[dict]:
    with connect() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def validate_readonly_sql(sql: str) -> None:
    normalized = sql.strip().lower()
    if not normalized.startswith("select "):
        raise ValueError("Only SELECT queries are allowed.")
    if ";" in normalized:
        raise ValueError("Semicolons are not allowed in generated SQL.")
    for keyword in BLOCKED_SQL:
        if f" {keyword} " in f" {normalized} ":
            raise ValueError(f"Blocked SQL keyword: {keyword}")
    if "transactions" not in normalized and "personas" not in normalized:
        raise ValueError("Generated SQL must query an allowed table.")


def execute_readonly_sql(sql: str) -> list[dict]:
    validate_readonly_sql(sql)
    return fetch_all(sql)

