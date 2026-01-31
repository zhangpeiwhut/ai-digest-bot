from datetime import datetime, timezone

from .utils import normalize_text


def load_keywords(lines):
    return [normalize_text(x) for x in lines if x]


def score_item(item, positive_keywords, now=None):
    now = now or datetime.now(timezone.utc)
    score = 0.0
    dt = item.get("updated_at") or item.get("published_at")
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt)
        except Exception:
            dt = None

    if dt:
        hours = (now - dt).total_seconds() / 3600.0
        if hours <= 12:
            score += 5.0
        elif hours <= 24:
            score += 3.0
        elif hours <= 72:
            score += 1.0
        else:
            score += 0.2

    text_blob = " ".join([
        item.get("title", ""),
        item.get("abstract", ""),
        item.get("summary", ""),
    ])
    text_norm = normalize_text(text_blob)
    for kw in positive_keywords:
        if kw and kw in text_norm:
            score += 0.5

    if item.get("source") == "hf_papers":
        upvotes = item.get("upvotes") or 0
        score += min(upvotes / 100.0, 1.0)
    if item.get("source") == "x_trends":
        score += 1.0

    return score
