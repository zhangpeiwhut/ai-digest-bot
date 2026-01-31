import logging

from .base import SendResult
from ..utils import http_request

logger = logging.getLogger(__name__)


def send(delivery, digest):
    config = delivery.get("channel_config", {})
    webhook = config.get("webhook_url")
    msgtype = (config.get("msgtype") or "markdown").lower()
    text = digest.get("message_text", "")

    if msgtype == "text":
        payload = {"msgtype": "text", "text": {"content": text}}
    else:
        payload = {"msgtype": "markdown", "markdown": {"content": text}}

    resp = http_request("POST", webhook, json_body=payload)
    if resp.status_code != 200:
        return SendResult(status="failed", error=f"HTTP {resp.status_code}")
    data = resp.json()
    if data.get("errcode") != 0:
        return SendResult(status="failed", error=str(data))
    return SendResult(status="sent")
