from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "fraud_static.db"


def build_static_db() -> str:
    transactions = pd.read_csv(DATA_DIR / "static_transactions.csv")
    personas = pd.read_csv(DATA_DIR / "personas.csv")

    import sqlite3

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        transactions.to_sql("transactions", conn, if_exists="replace", index=False)
        personas.to_sql("personas", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_transactions_id ON transactions(transaction_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_personas_user_id ON personas(user_id)")

    return str(DB_PATH)


if __name__ == "__main__":
    print(f"Static database built: {build_static_db()}")
