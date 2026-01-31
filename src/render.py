from datetime import datetime

import markdown as md

from .config import MESSAGE_MAX_LEN
from .utils import safe_truncate


def render_digest(subscriber_name, period, items, hide_sources, run_at, stats=None, article_url=None):
    date_str = run_at.strftime("%Y-%m-%d")
    period_label = "早报" if period == "AM" else "晚报"
    title = f"AI 进展{period_label} - {date_str}"

    lines = [f"# {title}", "", f"订阅者：{subscriber_name}", f"生成时间：{run_at.strftime('%Y-%m-%d %H:%M')}", ""]

    if not items:
        lines.append("暂无可用条目。")
    else:
        for idx, item in enumerate(items, 1):
            lines.append(f"{idx}. **{item.get('title','')}**")
            summary = item.get("summary")
            if summary:
                lines.append(f"   - {summary}")
            meta = []
            if item.get("source"):
                meta.append(item.get("source"))
            if item.get("category"):
                meta.append(item.get("category"))
            if item.get("published_at"):
                meta.append(item.get("published_at"))
            if meta:
                lines.append(f"   - {' | '.join(meta)}")
            if not hide_sources and item.get("url"):
                lines.append(f"   - {item.get('url')}")
            lines.append("")

    if article_url:
        lines.append(f"公众号文章：{article_url}")

    if stats:
        lines.append("")
        lines.append("---")
        lines.append("统计：" + ", ".join([f"{k}:{v}" for k, v in stats.items()]))

    markdown_text = "\n".join(lines).strip() + "\n"

    # Plain text message
    msg_lines = [title, f"订阅者：{subscriber_name}"]
    for idx, item in enumerate(items, 1):
        msg_lines.append(f"{idx}) {item.get('title','')}")
        summary = item.get("summary")
        if summary:
            msg_lines.append(f"- {summary}")
        if not hide_sources and item.get("url"):
            msg_lines.append(item.get("url"))
    if article_url:
        msg_lines.append(f"公众号文章：{article_url}")
    message_text = safe_truncate("\n".join(msg_lines), MESSAGE_MAX_LEN)

    return {
        "title": title,
        "date": date_str,
        "period": period,
        "markdown": markdown_text,
        "message_text": message_text,
    }


def markdown_to_html(markdown_text: str) -> str:
    return md.markdown(markdown_text, extensions=["extra"])
