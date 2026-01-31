import logging
import time

from .base import SendResult
from ..config import ASSETS_DIR
from ..db import update_delivery_config
from ..render import markdown_to_html
from ..utils import http_request

logger = logging.getLogger(__name__)


def _get_cached_token(config):
    token = config.get("_access_token")
    expires_at = config.get("_token_expires_at", 0)
    if token and time.time() < expires_at:
        return token
    return None


def _fetch_token(config):
    url = "https://api.weixin.qq.com/cgi-bin/token"
    resp = http_request(
        "GET",
        url,
        params={"grant_type": "client_credential", "appid": config.get("appid"), "secret": config.get("appsecret")},
    )
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code}"
    data = resp.json()
    if data.get("errcode"):
        return None, str(data)
    token = data.get("access_token")
    expires_in = data.get("expires_in", 7200)
    return token, int(time.time() + expires_in - 60)


def _ensure_thumb_media_id(config, access_token):
    thumb_media_id = config.get("thumb_media_id")
    if thumb_media_id:
        return thumb_media_id

    cover_path = config.get("cover_image_path") or str(ASSETS_DIR / "wechat_cover.jpg")
    try:
        with open(cover_path, "rb") as f:
            files = {"media": f}
            url = "https://api.weixin.qq.com/cgi-bin/material/add_material"
            resp = http_request("POST", url, params={"access_token": access_token, "type": "image"}, files=files)
        if resp.status_code != 200:
            logger.warning("OA upload cover failed: %s", resp.status_code)
            return None
        data = resp.json()
        thumb_media_id = data.get("media_id")
        if thumb_media_id:
            config["thumb_media_id"] = thumb_media_id
        return thumb_media_id
    except FileNotFoundError:
        logger.warning("cover image not found: %s", cover_path)
        return None


def _create_draft(access_token, article):
    url = "https://api.weixin.qq.com/cgi-bin/draft/add"
    resp = http_request("POST", url, params={"access_token": access_token}, json_body={"articles": [article]})
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code}"
    data = resp.json()
    if data.get("errcode"):
        return None, str(data)
    return data.get("media_id"), None


def _submit_freepublish(access_token, draft_id):
    url = "https://api.weixin.qq.com/cgi-bin/freepublish/submit"
    resp = http_request("POST", url, params={"access_token": access_token}, json_body={"draft_id": draft_id})
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code}"
    data = resp.json()
    if data.get("errcode"):
        return None, str(data)
    return data.get("publish_id"), None


def _get_publish(access_token, publish_id):
    url = "https://api.weixin.qq.com/cgi-bin/freepublish/get"
    resp = http_request("POST", url, params={"access_token": access_token}, json_body={"publish_id": publish_id})
    if resp.status_code != 200:
        return None
    data = resp.json()
    if data.get("errcode"):
        return None
    try:
        if data.get("article_url"):
            return data.get("article_url")
        article_detail = data.get("article_detail", {})
        items = article_detail.get("item", [])
        if items:
            return items[0].get("url")
    except Exception:
        return None
    return None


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

    thumb_media_id = _ensure_thumb_media_id(config, token)
    if not thumb_media_id:
        return SendResult(status="failed", error="thumb_media_id missing")

    html = markdown_to_html(digest.get("markdown", ""))
    title_prefix = config.get("title_prefix", "AI 进展早报/晚报")
    title = f"{title_prefix} - {digest.get('date')}{'-' + digest.get('period') if digest.get('period') else ''}"
    article = {
        "title": title,
        "author": config.get("author", "AI Digest"),
        "content": html,
        "thumb_media_id": thumb_media_id,
        "need_open_comment": int(config.get("need_open_comment", 0)),
        "only_fans_can_comment": int(config.get("only_fans_can_comment", 0)),
        "show_cover_pic": 0,
    }

    draft_id, err = _create_draft(token, article)
    if err:
        return SendResult(status="failed", error=err)

    publish_id, err = _submit_freepublish(token, draft_id)
    if err:
        return SendResult(status="failed", error=err)

    article_url = None
    for _ in range(3):
        time.sleep(2)
        article_url = _get_publish(token, publish_id)
        if article_url:
            break

    if "thumb_media_id" in config and conn is not None:
        update_delivery_config(conn, delivery["id"], config)

    return SendResult(status="sent", article_url=article_url)
