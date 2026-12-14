import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import pandas as pd
from config import BASE_DIR, DB_PATH

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
DB_PATH = BASE_DIR / "data" / "hoax_scraper.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as conn:
        conn.executescript(schema_sql)
        conn.commit()


def get_cached_analysis(input_hash: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM analysis_results WHERE input_hash = ?",
            (input_hash,),
        ).fetchone()
        if not row:
            return None
        data = dict(row)
        data["matched_refs"] = json.loads(data["matched_refs"]) if data.get("matched_refs") else []
        return data


def save_analysis_result(payload: dict[str, Any]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    matched_json = json.dumps(payload.get("matched_refs", []), ensure_ascii=False)
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO analysis_results (
                article_id, input_hash, input_text, status_indication,
                bias_indicator, summary_text, eli5_text, matched_refs, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.get("article_id"),
                payload["input_hash"],
                payload["input_text"],
                payload["status_indication"],
                payload.get("bias_indicator", "Belum dianalisis"),
                payload["summary_text"],
                payload["eli5_text"],
                matched_json,
                now,
            ),
        )
        conn.commit()


def load_table_df(table_name: str, limit: int = 100) -> pd.DataFrame:
    allowed = {"articles", "fact_checks", "analysis_results", "scrape_logs"}
    if table_name not in allowed:
        raise ValueError(f"Tabel tidak diizinkan: {table_name}")
    with get_connection() as conn:
        return pd.read_sql_query(
            f"SELECT * FROM {table_name} ORDER BY id DESC LIMIT ?",
            conn,
            params=(limit,),
        )

if __name__ == "__main__":
    init_db()
    print(f"Database berhasil diinisialisasi di: {DB_PATH}")