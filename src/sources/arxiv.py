import logging

import feedparser

from ..utils import http_request, parse_datetime, url_hash, title_hash
from ..config import HTTP_TIMEOUT

logger = logging.getLogger(__name__)


def fetch(categories, max_results=50):
    items = []
    for cat in categories:
        url = (
            "http://export.arxiv.org/api/query"
            f"?search_query=cat:{cat}"
            "&start=0"
            f"&max_results={max_results}"
            "&sortBy=submittedDate&sortOrder=descending"
        )
        resp = http_request("GET", url, timeout=HTTP_TIMEOUT)
        if resp.status_code != 200:
            logger.warning("arXiv fetch failed %s: %s", resp.status_code, url)
            continue
        feed = feedparser.parse(resp.text)
        for entry in feed.entries:
            link = entry.get("link")
            title = entry.get("title", "").replace("\n", " ").strip()
            abstract = entry.get("summary", "").replace("\n", " ").strip()
            published = parse_datetime(entry.get("published"))
            updated = parse_datetime(entry.get("updated"))
            authors = [a.name for a in entry.get("authors", [])]
            arxiv_id = entry.get("id")
            item = {
                "source": "arxiv",
                "title": title,
                "url": link,
                "url_hash": url_hash(link),
                "title_hash": title_hash(title),
                "abstract": abstract,
                "authors": authors,
                "published_at": published.isoformat() if published else None,
                "updated_at": updated.isoformat() if updated else None,
                "category": cat,
                "arxiv_id": arxiv_id,
            }
            items.append(item)
    return items
