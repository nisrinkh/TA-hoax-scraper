import time
import requests
from config import REQUEST_TIMEOUT

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; HoaxResearchScraper/1.0; "
        "+https://example.org/bot-info)"
    ),
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
}


def fetch_html(
    url: str,
    retries: int = 2,
    delay_seconds: float = 1.0,
    timeout: int = REQUEST_TIMEOUT,
) -> tuple[str | None, str | None]:
    """
    Mengambil HTML dari URL.
    Mengembalikan tuple: (html_text, error_message).
    """
    last_error: str | None = None

    for attempt in range(retries + 1):
        try:
            if attempt > 0 and delay_seconds > 0:
                time.sleep(delay_seconds * attempt)

            response = requests.get(
                url,
                headers=DEFAULT_HEADERS,
                timeout=timeout,
            )
            response.raise_for_status()

            response.encoding = response.apparent_encoding or "utf-8"
            return response.text, None

        except requests.RequestException as exc:
            last_error = f"{type(exc).__name__}: {exc}"

    return None, last_error