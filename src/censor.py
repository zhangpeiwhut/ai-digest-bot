from .utils import extract_domain, normalize_text


def load_blocklist(lines):
    return {normalize_text(x) for x in lines if x}


def is_blocked(item, blocked_keywords, blocked_domains, subscriber_settings, safe_mode, safe_sources):
    source = item.get("source")
    if safe_mode:
        allow_sources = set(safe_sources)
        allow_override = set(subscriber_settings.get("allow_sources", []) or [])
        allow_sources |= allow_override
        if source not in allow_sources:
            return True

    url = item.get("url") or ""
    domain = extract_domain(url)

    allow_domains = {d.lower() for d in (subscriber_settings.get("allow_domains", []) or [])}
    deny_domains = {d.lower() for d in (subscriber_settings.get("deny_domains", []) or [])}

    if domain in deny_domains:
        return True
    if domain in blocked_domains and domain not in allow_domains:
        return True

    allow_keywords = {normalize_text(k) for k in (subscriber_settings.get("allow_keywords", []) or [])}
    deny_keywords = {normalize_text(k) for k in (subscriber_settings.get("deny_keywords", []) or [])}

    text_blob = " ".join([
        item.get("title", ""),
        item.get("abstract", ""),
        item.get("summary", ""),
    ])
    text_norm = normalize_text(text_blob)

    for kw in deny_keywords:
        if kw and kw in text_norm:
            return True

    for kw in blocked_keywords:
        if kw and kw in text_norm and kw not in allow_keywords:
            return True

    return False


def filter_items(items, blocked_keywords, blocked_domains, subscriber_settings, safe_mode=True, safe_sources=None):
    safe_sources = safe_sources or {"arxiv", "hf_papers"}
    out = []
    for item in items:
        if is_blocked(item, blocked_keywords, blocked_domains, subscriber_settings, safe_mode, safe_sources):
            continue
        out.append(item)
    return out
