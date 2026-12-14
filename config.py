import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = os.getenv("DB_PATH", str(DATA_DIR / "hoax_scraper.db"))
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
REQUEST_TIMEOUT = 15
SIMILARITY_THRESHOLD = 0.55
