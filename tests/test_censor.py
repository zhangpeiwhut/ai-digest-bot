from src.censor import filter_items


def test_blocked_keyword():
    items = [{"title": "Politics and AI", "url": "https://example.com", "source": "arxiv"}]
    blocked_keywords = {"politics"}
    blocked_domains = set()
    out = filter_items(items, blocked_keywords, blocked_domains, {}, safe_mode=True, safe_sources={"arxiv"})
    assert len(out) == 0


def test_allow_override():
    items = [{"title": "Politics and AI", "url": "https://example.com", "source": "arxiv"}]
    blocked_keywords = {"politics"}
    blocked_domains = set()
    settings = {"allow_keywords": ["politics"]}
    out = filter_items(items, blocked_keywords, blocked_domains, settings, safe_mode=True, safe_sources={"arxiv"})
    assert len(out) == 1
