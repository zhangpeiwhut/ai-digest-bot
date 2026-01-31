import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
CONFIG_DIR = BASE_DIR / "config"
DATA_DIR = BASE_DIR / "data"
DIGESTS_DIR = BASE_DIR / "digests"
ASSETS_DIR = BASE_DIR / "assets"

DB_PATH = DATA_DIR / "app.db"

TZ_DEFAULT = os.getenv("TZ_DEFAULT", "Asia/Shanghai")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "20"))

SAFE_MODE = os.getenv("SAFE_MODE", "true").lower() in {"1", "true", "yes", "y"}
SAFE_SOURCES = {"arxiv", "hf_papers"}

ENABLE_LLM = os.getenv("ENABLE_LLM", "false").lower() in {"1", "true", "yes", "y"}
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

X_BEARER_TOKEN = os.getenv("X_BEARER_TOKEN", "")
X_TRENDS_WOEID = int(os.getenv("X_TRENDS_WOEID", "1"))

DEFAULT_ARXIV_CATEGORIES_FILE = CONFIG_DIR / "default_arxiv_categories.json"
POSITIVE_KEYWORDS_FILE = CONFIG_DIR / "positive_keywords.txt"
BLOCKED_KEYWORDS_FILE = CONFIG_DIR / "blocked_keywords.txt"
BLOCKED_DOMAINS_FILE = CONFIG_DIR / "blocked_domains.txt"

MAX_ITEMS = int(os.getenv("MAX_ITEMS", "20"))
MESSAGE_MAX_LEN = int(os.getenv("MESSAGE_MAX_LEN", "3500"))

PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v1")


def load_json_list(path: Path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_lines(path: Path):
    if not path.exists():
        return []
    lines = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            lines.append(s)
    return lines
