from dataclasses import dataclass
import re
from typing import Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from analysis.cleaner import clean_text
from config import SIMILARITY_THRESHOLD
from database.db import get_connection


@dataclass
class DetectionOutput:
    status_indication: str
    bias_indicator: str
    bias_score: float
    matched_refs: list[dict[str, Any]]
    top_similarity: float


SENSATIONAL_PATTERNS: list[tuple[str, float]] = [
    (r"\b(segera\s+sebarkan|viralkan|bagikan\s+sekarang)\b", 0.25),
    (r"\b(rahasia\s+disembunyikan|ditutupi\s+pemerintah|media\s+takut)\b", 0.25),
    (r"\b(100%\s+sembuh|bukti\s+nyata|mengejutkan|gempar|awas|waspada)\b", 0.20),
    (r"\b(pasti\s+terjadi|wajib\s+tahu|tidak\s+masuk\s+akal|hoaks\s+atau\s+fakta)\b", 0.15),
]


def _fetch_fact_checks(limit: int = 5000) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, claim_text, fact_summary, verdict_label, reference_url, source_name
            FROM fact_checks
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def match_references(
    query_text: str,
    top_k: int = 3,
    threshold: float = SIMILARITY_THRESHOLD,
) -> tuple[list[dict[str, Any]], float]:
    cleaned_query = clean_text(query_text)
    if not cleaned_query:
        return [], 0.0

    records = _fetch_fact_checks()
    if not records:
        return [], 0.0

    corpus = [
        clean_text(f"{r.get('claim_text', '')} {r.get('fact_summary', '')}")
        for r in records
    ]
    if not any(corpus):
        return [], 0.0

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
    matrix = vectorizer.fit_transform(corpus + [cleaned_query])
    ref_vectors = matrix[:-1]
    query_vector = matrix[-1]

    scores = cosine_similarity(query_vector, ref_vectors).flatten()
    ranked_indices = scores.argsort()[::-1]

    top_score = float(scores[ranked_indices[0]]) if len(ranked_indices) > 0 else 0.0
    matched: list[dict[str, Any]] = []

    for idx in ranked_indices:
        score = float(scores[idx])
        if score < threshold:
            break
        item = records[int(idx)]
        matched.append({
            "id": item.get("id"),
            "claim_text": item.get("claim_text", ""),
            "fact_summary": item.get("fact_summary", ""),
            "verdict_label": item.get("verdict_label") or "Perlu Verifikasi",
            "reference_url": item.get("reference_url") or "",
            "source_name": item.get("source_name") or "Arsip Rujukan",
            "similarity": round(score, 4),
        })
        if len(matched) >= top_k:
            break

    return matched, round(top_score, 4)


def analyze_language_style(text: str) -> tuple[str, float]:
    cleaned = clean_text(text)
    if not cleaned:
        return "Relatif Netral / Informatif", 0.0

    score = 0.0
    length = max(len(cleaned), 1)

    # 1. Tanda seru & tanda tanya berlebih
    exclamations = cleaned.count("!")
    questions = cleaned.count("?")
    if exclamations >= 2:
        score += min(0.25, 0.08 * exclamations)
    if questions >= 3:
        score += 0.10

    # 2. Rasio huruf kapital pada teks cukup panjang
    letters = [ch for ch in cleaned if ch.isalpha()]
    if len(letters) >= 15:
        upper_ratio = sum(1 for ch in letters if ch.isupper()) / len(letters)
        if upper_ratio >= 0.45:
            score += 0.25
        elif upper_ratio >= 0.25:
            score += 0.12

    # 3. Kata/frasa bernada mendesak atau sensasional
    lowered = cleaned.lower()
    for pattern, weight in SENSATIONAL_PATTERNS:
        if re.search(pattern, lowered):
            score += weight

    # 4. Teks sangat pendek dengan banyak tanda baca/kata seru
    if length < 80 and exclamations >= 1:
        score += 0.10

    final_score = round(min(score, 1.0), 4)

    if final_score >= 0.60:
        label = "Cenderung Sensasional / Emosional"
    elif final_score >= 0.25:
        label = "Agak Provokatif / Perlu Dicermati"
    else:
        label = "Relatif Netral / Informatif"

    return label, final_score


def combine_indication(
    matched_refs: list[dict[str, Any]],
    top_similarity: float,
    bias_score: float,
) -> str:
    if matched_refs and top_similarity >= SIMILARITY_THRESHOLD:
        top_verdict = (matched_refs[0].get("verdict_label") or "").lower()
        if any(k in top_verdict for k in ("hoaks", "hoax", "terbantahkan", "salah", "palsu")):
            return "Mirip Bantahan Cek Fakta"
        if any(k in top_verdict for k in ("valid", "terverifikasi", "benar", "fakta")):
            return "Sejalan dengan Rujukan Terverifikasi"
        return "Ditemukan Rujukan Terkait"

    if bias_score >= 0.60:
        return "Cenderung Sensasional (Perlu Verifikasi)"

    return "Perlu Verifikasi"


def run_detection(text: str, top_k: int = 3) -> dict[str, Any]:
    cleaned = clean_text(text)
    matched_refs, top_similarity = match_references(cleaned, top_k=top_k)
    bias_label, bias_score = analyze_language_style(cleaned)
    status_indication = combine_indication(matched_refs, top_similarity, bias_score)

    output = DetectionOutput(
        status_indication=status_indication,
        bias_indicator=bias_label,
        bias_score=bias_score,
        matched_refs=matched_refs,
        top_similarity=top_similarity,
    )
    return {
        "status_indication": output.status_indication,
        "bias_indicator": output.bias_indicator,
        "bias_score": output.bias_score,
        "matched_refs": output.matched_refs,
        "top_similarity": output.top_similarity,
    }
