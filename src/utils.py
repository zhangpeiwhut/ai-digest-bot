import hashlib
import json
import logging
import random
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse, urlunparse

import requests
from dateutil import parser as dateparser

from .config import HTTP_TIMEOUT, LOG_LEVEL


def setup_logging():
    level = getattr(logging, LOG_LEVEL.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def ensure_dir(path):
    path.mkdir(parents=True, exist_ok=True)


def normalize_text(text: str) -> str:
    return " ".join(text.strip().lower().split()) if text else ""


def normalize_url(url: str) -> str:
    if not url:
        return ""
    url = url.strip()
    parts = urlparse(url)
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/")
    return urlunparse((parts.scheme, netloc, path, "", "", ""))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def url_hash(url: str) -> str:
    return sha256_text(normalize_url(url))


def title_hash(title: str) -> str:
    return sha256_text(normalize_text(title))


def safe_truncate(text: str, max_len: int) -> str:
    if text is None:
        return ""
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_datetime(value: str):
    if not value:
        return None
    try:
        return dateparser.parse(value)
    except Exception:
        return None


def http_request(
    method: str,
    url: str,
    headers=None,
    params=None,
    json_body=None,
    data=None,
    files=None,
    timeout: float = HTTP_TIMEOUT,
    retries: int = 3,
    backoff: float = 1.6,
    retry_statuses=(429, 500, 502, 503, 504),
):
    last_exc = None
    for attempt in range(retries):
        try:
            resp = requests.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json_body,
                data=data,
                files=files,
                timeout=timeout,
            )
            if resp.status_code in retry_statuses and attempt < retries - 1:
                sleep_s = (backoff ** attempt) + random.random()
                time.sleep(sleep_s)
                continue
            return resp
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < retries - 1:
                sleep_s = (backoff ** attempt) + random.random()
                time.sleep(sleep_s)
                continue
            raise exc
    if last_exc:
        raise last_exc


def dumps(data) -> str:
    return json.dumps(data, ensure_ascii=False)


def loads(text: str):
    if not text:
        return None
    return json.loads(text)


def extract_domain(url: str) -> str:
    if not url:
        return ""
    return urlparse(url).netloc.lower()


def time_window_end(start: datetime, hours: int):
    return start + timedelta(hours=hours)
