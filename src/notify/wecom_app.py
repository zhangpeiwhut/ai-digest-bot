import logging
import time

from .base import SendResult
from ..utils import http_request
from ..db import update_delivery_config

logger = logging.getLogger(__name__)


def _get_cached_token(config):
    token = config.get("_access_token")
    expires_at = config.get("_token_expires_at", 0)
    if token and time.time() < expires_at:
        return token
    return None


def _fetch_token(config):
    url = "https://qyapi.weixin.qq.com/cgi-bin/gettoken"
    resp = http_request("GET", url, params={"corpid": config.get("corpid"), "corpsecret": config.get("corpsecret")})
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code}"
    data = resp.json()
    if data.get("errcode") != 0:
        return None, str(data)
    token = data.get("access_token")
    expires_in = data.get("expires_in", 7200)
    return token, int(time.time() + expires_in - 60)


def send(delivery, digest, conn):
    config = delivery.get("channel_config", {})
    token = _get_cached_token(config)
    if not token:
        token, expires_at = _fetch_token(config)
        if not token:
            return SendResult(status="failed", error=str(expires_at))
        config["_access_token"] = token
        config["_token_expires_at"] = expires_at
        if conn is not None:
            update_delivery_config(conn, delivery["id"], config)

    msgtype = (config.get("msgtype") or "markdown").lower()
    payload = {
        "touser": config.get("touser", ""),
        "toparty": config.get("toparty", ""),
        "totag": config.get("totag", ""),
        "agentid": config.get("agentid"),
        "msgtype": msgtype,
    }
    if msgtype == "text":
        payload["text"] = {"content": digest.get("message_text", "")}
    else:
        payload["markdown"] = {"content": digest.get("message_text", "")}

    url = "https://qyapi.weixin.qq.com/cgi-bin/message/send"
    resp = http_request("POST", url, params={"access_token": token}, json_body=payload)
    if resp.status_code != 200:
        return SendResult(status="failed", error=f"HTTP {resp.status_code}")
    data = resp.json()
    if data.get("errcode") != 0:
        return SendResult(status="failed", error=str(data))

    invalid = data.get("invaliduser")
    if invalid:
        logger.warning("WeCom invalid user(s): %s", invalid)
    return SendResult(status="sent")
