from src.pipeline import _dedupe_items
from src.utils import url_hash, title_hash


def test_dedupe_by_url():
    items = [
        {"url": "https://a.com", "title": "A", "url_hash": url_hash("https://a.com"), "title_hash": title_hash("A")},
        {"url": "https://a.com", "title": "B", "url_hash": url_hash("https://a.com"), "title_hash": title_hash("B")},
    ]
    out = _dedupe_items(items)
    assert len(out) == 1


def test_dedupe_by_title():
    items = [
        {"url": "https://a.com", "title": "Same", "url_hash": url_hash("https://a.com"), "title_hash": title_hash("Same")},
        {"url": "https://b.com", "title": "Same", "url_hash": url_hash("https://b.com"), "title_hash": title_hash("Same")},
    ]
    out = _dedupe_items(items)
    assert len(out) == 1
