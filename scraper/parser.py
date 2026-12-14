from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import trafilatura
from analysis.cleaner import clean_text


def extract_source_domain(url: str) -> str:
    parsed = urlparse(url)
    return parsed.netloc.lower().removeprefix("www.")


def parse_article_list(
    html: str,
    base_url: str = "https://turnbackhoax.id/articles",
) -> list[dict[str, str]]:
    """
    Mengekstrak daftar kandidat artikel (title, url) dari halaman daftar.
    Catatan: selektor/aturan filter perlu dicek ulang pada HTML aktual situs target.
    """
    soup = BeautifulSoup(html, "html.parser")
    base_domain = extract_source_domain(base_url)

    seen_urls: set[str] = set()
    items: list[dict[str, str]] = []

    for anchor in soup.find_all("a", href=True):
        raw_href = anchor["href"].strip()
        if not raw_href or raw_href.startswith("#") or raw_href.startswith("javascript:"):
            continue

        full_url = urljoin(base_url, raw_href).split("#")[0].rstrip("/")
        if extract_source_domain(full_url) != base_domain:
            continue

        # Hindari halaman daftar itu sendiri atau tautan kategori/tag umum
        path = urlparse(full_url).path.strip("/")
        if not path or path in {"articles", "category", "tag", "author", "page"}:
            continue
        if any(path.startswith(prefix) for prefix in ("category/", "tag/", "author/", "page/")):
            continue

        title = clean_text(anchor.get_text(" ", strip=True))
        # Judul artikel periksa fakta biasanya cukup panjang (bukan sekadar label tombol/menu)
        if len(title) < 15:
            continue

        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)

        items.append({
            "title": title,
            "url": full_url,
        })

    return items


def parse_article_detail(html: str, url: str) -> dict[str, str]:
    """
    Mengekstrak judul dan isi utama artikel periksa fakta.
    """
    extracted = trafilatura.extract(
        html,
        url=url,
        include_comments=False,
        include_tables=False,
    )
    body_text = clean_text(extracted or "")

    title = ""
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    if h1:
        title = clean_text(h1.get_text(" ", strip=True))
    elif soup.title and soup.title.string:
        title = clean_text(soup.title.string)

    return {
        "url": url,
        "source_domain": extract_source_domain(url),
        "title": title,
        "body_text": body_text,
    }