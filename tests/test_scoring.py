from datetime import datetime, timezone, timedelta

from src.scoring import score_item


def test_scoring_recency_and_keywords():
    now = datetime.now(timezone.utc)
    item = {
        "title": "New multimodal agent",
        "abstract": "multimodal agent",
        "published_at": (now - timedelta(hours=2)).isoformat(),
    }
    score = score_item(item, ["multimodal", "agent"], now=now)
    assert score >= 6.0
