from datetime import datetime, timezone
from database.db import get_connection, init_db

SEED_ITEMS = [
    {
        "claim_text": "Air rebusan bawang putih dapat menyembuhkan diabetes dalam 3 hari",
        "fact_summary": (
            "Tidak ada bukti klinis yang mendukung penyembuhan diabetes dalam beberapa hari. "
            "Penanganan diabetes memerlukan pemantauan medis dan pola hidup terukur."
        ),
        "verdict_label": "Terbantahkan",
        "reference_url": "https://contoh-rujukan.example/diabetes-bawang-putih",
        "source_name": "Seed Awal",
    },
    {
        "claim_text": "Bantuan dana tunai cair melalui tautan formulir yang meminta PIN atau OTP",
        "fact_summary": (
            "Kanal resmi tidak meminta PIN, kata sandi, atau kode OTP melalui formulir "
            "tautan tidak resmi."
        ),
        "verdict_label": "Waspada Penipuan",
        "reference_url": "https://contoh-rujukan.example/tautan-bantuan",
        "source_name": "Seed Awal",
    },
]


def run_seed() -> int:
    init_db()
    now = datetime.now(timezone.utc).isoformat()
    inserted = 0

    with get_connection() as conn:
        for row in SEED_ITEMS:
            exists = conn.execute(
                "SELECT 1 FROM fact_checks WHERE claim_text = ? AND source_name = ?",
                (row["claim_text"], row["source_name"]),
            ).fetchone()
            if not exists:
                conn.execute(
                    """
                    INSERT INTO fact_checks (
                        claim_text, fact_summary, verdict_label,
                        reference_url, source_name, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row["claim_text"],
                        row["fact_summary"],
                        row["verdict_label"],
                        row["reference_url"],
                        row["source_name"],
                        now,
                    ),
                )
                inserted += 1
        conn.commit()
    return inserted


if __name__ == "__main__":
    total = run_seed()
    print(f"Seed selesai. {total} baris baru ditambahkan.")