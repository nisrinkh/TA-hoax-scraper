PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE,
    source_domain TEXT,
    title TEXT,
    body_text TEXT NOT NULL,
    published_at TEXT,
    scraped_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_text TEXT NOT NULL,
    fact_summary TEXT NOT NULL,
    verdict_label TEXT,
    reference_url TEXT,
    source_name TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id INTEGER,
    input_hash TEXT UNIQUE NOT NULL,
    input_text TEXT NOT NULL,
    status_indication TEXT NOT NULL,
    bias_indicator TEXT,
    summary_text TEXT NOT NULL,
    eli5_text TEXT NOT NULL,
    matched_refs TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (article_id) REFERENCES articles(id)
);

CREATE TABLE IF NOT EXISTS scrape_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_url TEXT NOT NULL,
    status TEXT NOT NULL,
    items_count INTEGER DEFAULT 0,
    error_message TEXT,
    executed_at TEXT NOT NULL
);
