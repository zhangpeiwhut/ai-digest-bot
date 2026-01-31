import json
import logging
from datetime import datetime

from .config import (
    BLOCKED_DOMAINS_FILE,
    BLOCKED_KEYWORDS_FILE,
    MAX_ITEMS,
    POSITIVE_KEYWORDS_FILE,
    SAFE_MODE,
    SAFE_SOURCES,
    TZ_DEFAULT,
    X_BEARER_TOKEN,
    X_TRENDS_WOEID,
    DEFAULT_ARXIV_CATEGORIES_FILE,
)
from .db import (
    get_conn,
    init_db,
    insert_digest,
    insert_item_if_new,
    list_deliveries,
    list_subscribers,
    log_sent,
    update_digest,
)
from .censor import filter_items
from .render import render_digest
from .scoring import load_keywords, score_item
from .summarize import summarize_items
from .utils import ensure_dir, loads, now_utc, url_hash, title_hash
from .config import load_json_list, load_lines, DIGESTS_DIR
from .sources import arxiv, hf_papers, x_trends
from .notify import feishu_webhook, wecom_webhook, wecom_app, email_smtp, wechat_oa_publish

logger = logging.getLogger(__name__)


def _dedupe_items(items):
    seen_url = set()
    seen_title = set()
    out = []
    for item in items:
        if item.get("url_hash") in seen_url or item.get("title_hash") in seen_title:
            continue
        seen_url.add(item.get("url_hash"))
        seen_title.add(item.get("title_hash"))
        out.append(item)
    return out


def _load_settings(subscriber):
    if isinstance(subscriber.get("settings"), dict):
        return subscriber.get("settings") or {}
    settings = loads(subscriber.get("settings_json"))
    return settings or {}


def _fetch_sources(settings):
    categories = settings.get("arxiv_categories") or load_json_list(DEFAULT_ARXIV_CATEGORIES_FILE)
    items = []
    items.extend(arxiv.fetch(categories, max_results=50))
    items.extend(hf_papers.fetch())
    allow_sources = set(settings.get("allow_sources", []) or [])
    if settings.get("enable_x_trends") and (not SAFE_MODE or "x_trends" in allow_sources):
        items.extend(x_trends.fetch(settings.get("x_woeid", X_TRENDS_WOEID), X_BEARER_TOKEN))
    return items


def _ensure_hashes(items):
    for item in items:
        if not item.get("url_hash"):
            item["url_hash"] = url_hash(item.get("url", ""))
        if not item.get("title_hash"):
            item["title_hash"] = title_hash(item.get("title", ""))
    return items


def run_for_subscriber(conn, subscriber, period, run_at):
    settings = _load_settings(subscriber)
    hide_sources = bool(settings.get("hide_sources", False))

    items = _fetch_sources(settings)
    items = _ensure_hashes(items)
    items = _dedupe_items(items)

    blocked_keywords = set(load_lines(BLOCKED_KEYWORDS_FILE))
    blocked_domains = set(load_lines(BLOCKED_DOMAINS_FILE))

    items = filter_items(items, blocked_keywords, blocked_domains, settings, SAFE_MODE, SAFE_SOURCES)

    positive_keywords = load_keywords(load_lines(POSITIVE_KEYWORDS_FILE))
    positive_keywords.extend(settings.get("positive_keywords", []) or [])

    now = now_utc()
    for item in items:
        item["score"] = score_item(item, positive_keywords, now=now)

    items.sort(key=lambda x: x.get("score", 0), reverse=True)
    max_items = int(settings.get("max_items", MAX_ITEMS))
    items = items[:max_items]

    items = summarize_items(items, conn)

    stats = {}
    for item in items:
        stats[item.get("source")] = stats.get(item.get("source"), 0) + 1

    digest = render_digest(subscriber.get("name"), period, items, hide_sources, run_at, stats)

    # persist digest markdown
    subscriber_dir = DIGESTS_DIR / subscriber.get("name")
    ensure_dir(subscriber_dir)
    filename = f"{run_at.strftime('%Y-%m-%d')}-{period}.md"
    markdown_path = subscriber_dir / filename
    markdown_path.write_text(digest["markdown"], encoding="utf-8")

    digest_id = insert_digest(
        conn,
        subscriber["id"],
        run_at.isoformat(),
        period,
        str(markdown_path),
        digest["message_text"],
        stats,
    )

    # persist items
    for item in items:
        item_copy = dict(item)
        content_json = {k: v for k, v in item_copy.items() if k not in {"score"}}
        item_copy["content_json"] = content_json
        insert_item_if_new(conn, item_copy)

    # deliver
    deliveries = list_deliveries(conn, subscriber_id=subscriber["id"], active_only=True)
    oa_delivery = [d for d in deliveries if d["channel_type"] == "wechat_oa_publish"]
    other_deliveries = [d for d in deliveries if d["channel_type"] != "wechat_oa_publish"]

    article_url = None
    if oa_delivery:
        delivery = _format_delivery(oa_delivery[0])
        res = wechat_oa_publish.send(delivery, digest, conn)
        log_sent(conn, digest_id, oa_delivery[0]["id"], res.status, res.error)
        if res.article_url:
            article_url = res.article_url
            stats["wechat_article_url"] = article_url
            update_digest(conn, digest_id, stats=stats)

    if article_url and settings.get("include_article_url"):
        digest = render_digest(subscriber.get("name"), period, items, hide_sources, run_at, stats, article_url=article_url)
        markdown_path.write_text(digest["markdown"], encoding="utf-8")
        update_digest(conn, digest_id, message_text=digest.get("message_text"))

    for d in other_deliveries:
        delivery = _format_delivery(d)
        try:
            res = _send_delivery(delivery, digest, conn)
            log_sent(conn, digest_id, d["id"], res.status, res.error)
        except Exception as exc:
            logger.exception("delivery failed: %s", exc)
            log_sent(conn, digest_id, d["id"], "failed", str(exc))

    return digest


def run_for_subscriber_config(subscriber, deliveries, period, run_at, conn=None):
    settings = _load_settings(subscriber)
    hide_sources = bool(settings.get("hide_sources", False))

    items = _fetch_sources(settings)
    items = _ensure_hashes(items)
    items = _dedupe_items(items)

    blocked_keywords = set(load_lines(BLOCKED_KEYWORDS_FILE))
    blocked_domains = set(load_lines(BLOCKED_DOMAINS_FILE))

    items = filter_items(items, blocked_keywords, blocked_domains, settings, SAFE_MODE, SAFE_SOURCES)

    positive_keywords = load_keywords(load_lines(POSITIVE_KEYWORDS_FILE))
    positive_keywords.extend(settings.get("positive_keywords", []) or [])

    now = now_utc()
    for item in items:
        item["score"] = score_item(item, positive_keywords, now=now)

    items.sort(key=lambda x: x.get("score", 0), reverse=True)
    max_items = int(settings.get("max_items", MAX_ITEMS))
    items = items[:max_items]

    items = summarize_items(items, conn)

    stats = {}
    for item in items:
        stats[item.get("source")] = stats.get(item.get("source"), 0) + 1

    digest = render_digest(subscriber.get("name"), period, items, hide_sources, run_at, stats)

    subscriber_dir = DIGESTS_DIR / subscriber.get("name")
    ensure_dir(subscriber_dir)
    filename = f"{run_at.strftime('%Y-%m-%d')}-{period}.md"
    markdown_path = subscriber_dir / filename
    markdown_path.write_text(digest["markdown"], encoding="utf-8")

    if not deliveries:
        logger.warning("No deliveries configured for subscriber %s", subscriber.get("name"))
        return digest

    oa_delivery = [d for d in deliveries if d.get("channel_type") == "wechat_oa_publish"]
    other_deliveries = [d for d in deliveries if d.get("channel_type") != "wechat_oa_publish"]

    article_url = None
    if oa_delivery:
        res = wechat_oa_publish.send(oa_delivery[0], digest, conn)
        if res.article_url:
            article_url = res.article_url
            stats["wechat_article_url"] = article_url

    if article_url and settings.get("include_article_url"):
        digest = render_digest(subscriber.get("name"), period, items, hide_sources, run_at, stats, article_url=article_url)
        markdown_path.write_text(digest["markdown"], encoding="utf-8")

    for d in other_deliveries:
        try:
            _send_delivery(d, digest, conn)
        except Exception as exc:
            logger.exception("delivery failed: %s", exc)

    return digest


def _format_delivery(row):
    delivery = dict(row)
    delivery["channel_config"] = json.loads(delivery.get("channel_config_json") or "{}")
    return delivery


def _send_delivery(delivery, digest, conn):
    channel = delivery.get("channel_type")
    if channel == "feishu_webhook":
        return feishu_webhook.send(delivery, digest)
    if channel == "wecom_webhook":
        return wecom_webhook.send(delivery, digest)
    if channel == "wecom_app":
        return wecom_app.send(delivery, digest, conn)
    if channel == "email_smtp":
        return email_smtp.send(delivery, digest)
    if channel == "wechat_oa_publish":
        return wechat_oa_publish.send(delivery, digest, conn)
    raise ValueError(f"Unsupported channel: {channel}")


def run_for_all(period, subscriber_id=None, run_at=None):
    run_at = run_at or datetime.now()
    conn = get_conn()
    init_db(conn)
    subs = list_subscribers(conn, active_only=True)
    for sub in subs:
        if subscriber_id and sub["id"] != subscriber_id:
            continue
        try:
            run_for_subscriber(conn, dict(sub), period, run_at)
        except Exception as exc:
            logger.exception("pipeline failed for subscriber %s: %s", sub["id"], exc)
