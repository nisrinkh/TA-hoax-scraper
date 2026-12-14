import hashlib
import re


def clean_text(raw_text: str) -> str:
    if not raw_text:
        return ""
    text = re.sub(r"\s+", " ", raw_text).strip()
    return text


def make_input_hash(text: str) -> str:
    normalized = clean_text(text).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
