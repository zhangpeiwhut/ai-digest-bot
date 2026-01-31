import logging
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..utils import http_request, url_hash, title_hash

logger = logging.getLogger(__name__)

BASE_URL = "https://huggingface.co"
TRENDING_URL = "https://huggingface.co/papers/trending"


def fetch():
    items = []
    try:
        resp = http_request("GET", TRENDING_URL)
        if resp.status_code != 200:
            logger.warning("HF trending fetch failed: %s", resp.status_code)
            return []
        soup = BeautifulSoup(resp.text, "html.parser")

        seen = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if not href.startswith("/papers/"):
                continue
            url = urljoin(BASE_URL, href)
            if url in seen:
                continue
            title = a.get_text(strip=True)
            if not title or len(title) < 6:
                continue
            seen.add(url)
            item = {
                "source": "hf_papers",
                "title": title,
                "url": url,
                "url_hash": url_hash(url),
                "title_hash": title_hash(title),
                "abstract": "",
                "published_at": None,
                "updated_at": None,
                "upvotes": None,
            }
            items.append(item)
        return items
    except Exception as exc:
        logger.warning("HF parse failed: %s", exc)
        return []
