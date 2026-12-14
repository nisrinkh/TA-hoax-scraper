# Membaca CSV dan menulisnya ke SQLite
import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import pandas as pd
from database.db import get_connection, init_db


def _clean_text(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def import_fact_checks_from_csv(
    csv_path: Path,
    default_source: str = "CSV Import",
) -> int:
    if not csv_path.exists():
        raise FileNotFoundError(f"File CSV tidak ditemukan: {csv_path}")

    df = pd.read_csv(csv_path)
    if df.empty:
        return 0

    required_cols = {"claim_text", "fact_summary"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan di CSV: {sorted(missing)}")

    init_db()
    now = datetime.now(timezone.utc).isoformat()
    inserted = 0

    with get_connection() as conn:
        for _, row in df.iterrows():
            claim_text = _clean_text(row.get("claim_text", ""))
            if not claim_text:
                continue

            fact_summary = (
                _clean_text(row.get("fact_summary", ""))
                or "Belum ada ringkasan klarifikasi."
            )
            verdict_label = (
                _clean_text(row.get("verdict_label", ""))
                or "Perlu Verifikasi"
            )
            reference_url = _clean_text(row.get("reference_url", ""))
            source_name = _clean_text(row.get("source_name", "")) or default_source
            updated_at = _clean_text(row.get("updated_at", "")) or now

            exists = conn.execute(
                "SELECT 1 FROM fact_checks WHERE claim_text = ? AND source_name = ?",
                (claim_text, source_name),
            ).fetchone()
            if exists:
                continue

            conn.execute(
                """
                INSERT INTO fact_checks (
                    claim_text, fact_summary, verdict_label,
                    reference_url, source_name, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    claim_text,
                    fact_summary,
                    verdict_label,
                    reference_url,
                    source_name,
                    updated_at,
                ),
            )
            inserted += 1

        conn.commit()

    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Impor data dari file CSV ke tabel fact_checks di SQLite."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path("data/hf_fact_checks.csv"),
        help="Path file CSV (default: data/hf_fact_checks.csv)",
    )
    parser.add_argument(
        "--source",
        type=str,
        default="HF / Olahan Colab",
        help="Nama sumber cadangan jika kolom source_name kosong",
    )
    args = parser.parse_args()

    total = import_fact_checks_from_csv(args.csv, args.source)
    print(f"Impor selesai. {total} baris baru masuk ke tabel fact_checks.")


if __name__ == "__main__":
    main()
