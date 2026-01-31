import logging

from .config import ENABLE_LLM, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, PROMPT_VERSION
from .db import get_summary, save_summary
from .utils import http_request, safe_truncate

logger = logging.getLogger(__name__)


def _heuristic_summary(item):
    text = item.get("abstract") or item.get("summary") or ""
    return safe_truncate(text.strip(), 240)


def _call_llm(prompt_text):
    url = f"{LLM_BASE_URL}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": "你是研究助理，请用中文给出1-2条简洁要点，说明该条目为何值得关注。"},
            {"role": "user", "content": prompt_text},
        ],
        "temperature": 0.2,
    }
    resp = http_request("POST", url, headers=headers, json_body=payload)
    if resp.status_code != 200:
        logger.warning("LLM error: %s %s", resp.status_code, resp.text[:200])
        return None
    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def summarize_items(items, conn=None):
    for item in items:
        url_hash = item.get("url_hash")
        if conn is not None:
            cached = get_summary(conn, url_hash, LLM_MODEL, PROMPT_VERSION)
            if cached:
                item["summary"] = cached
                continue

        if not ENABLE_LLM or not LLM_BASE_URL or not LLM_API_KEY:
            item["summary"] = _heuristic_summary(item)
            continue

        prompt = f"标题：{item.get('title', '')}\n摘要：{item.get('abstract', '')}"
        summary = _call_llm(prompt)
        if not summary:
            summary = _heuristic_summary(item)
        item["summary"] = summary
        if summary and conn is not None:
            save_summary(conn, url_hash, LLM_MODEL, PROMPT_VERSION, summary)
    return items
