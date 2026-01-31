import logging

from .base import SendResult
from ..utils import http_request

logger = logging.getLogger(__name__)


def send(delivery, digest):
    config = delivery.get("channel_config", {})
    webhook = config.get("webhook_url")
    msg_format = (config.get("msg_format") or "text").lower()
    text = digest.get("message_text", "")
    title = digest.get("title", "AI Digest")

    if msg_format == "post":
        payload = {
            "msg_type": "post",
            "content": {
                "post": {
                    "zh_cn": {
                        "title": title,
                        "content": [[{"tag": "text", "text": text}]],
                    }
                }
            },
        }
    elif msg_format == "card":
        payload = {
            "msg_type": "interactive",
            "card": {
                "config": {"wide_screen_mode": True},
                "header": {"title": {"tag": "plain_text", "content": title}},
                "elements": [{"tag": "div", "text": {"tag": "lark_md", "content": text}}],
            },
        }
    else:
        payload = {"msg_type": "text", "content": {"text": text}}

    resp = http_request("POST", webhook, json_body=payload)
    if resp.status_code != 200:
        return SendResult(status="failed", error=f"HTTP {resp.status_code}")
    data = resp.json()
    if data.get("StatusCode", 0) != 0:
        return SendResult(status="failed", error=str(data))
    return SendResult(status="sent")
