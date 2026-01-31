import logging
from datetime import datetime, timezone

from ..utils import http_request, url_hash, title_hash

logger = logging.getLogger(__name__)


def fetch(woeid, bearer_token):
    if not bearer_token:
        return []
    url = "https://api.twitter.com/1.1/trends/place.json"
    headers = {"Authorization": f"Bearer {bearer_token}"}
    resp = http_request("GET", url, headers=headers, params={"id": woeid})
    if resp.status_code != 200:
        logger.warning("X trends failed: %s %s", resp.status_code, resp.text[:200])
        return []
    data = resp.json()
    items = []
    now = datetime.now(timezone.utc).isoformat()
    for entry in data[0].get("trends", []):
        name = entry.get("name")
        trend_url = entry.get("url")
        if not name:
            continue
        items.append({
            "source": "x_trends",
            "title": name,
            "url": trend_url,
            "url_hash": url_hash(trend_url or name),
            "title_hash": title_hash(name),
            "abstract": "",
            "published_at": now,
            "updated_at": now,
        })
    return items
