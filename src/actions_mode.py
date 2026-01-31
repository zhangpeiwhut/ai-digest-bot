import json
import logging
import os

from .config import TZ_DEFAULT

logger = logging.getLogger(__name__)


def _parse_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def _parse_list(value):
    if not value:
        return []
    text = str(value).strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            data = json.loads(text)
            if isinstance(data, list):
                return [str(x).strip() for x in data if str(x).strip()]
        except Exception:
            pass
    parts = []
    for chunk in text.replace("\n", ",").replace(";", ",").split(","):
        item = chunk.strip()
        if item:
            parts.append(item)
    return parts


def _parse_int(value, default=None):
    if value is None or str(value).strip() == "":
        return default
    try:
        return int(value)
    except Exception:
        return default


def build_actions_subscriber():
    name = os.getenv("ACTIONS_SUBSCRIBER_NAME", "ActionsSubscriber")
    timezone = os.getenv("ACTIONS_TIMEZONE", TZ_DEFAULT)

    settings = {}
    categories = _parse_list(os.getenv("ACTIONS_ARXIV_CATEGORIES"))
    if categories:
        settings["arxiv_categories"] = categories

    positive_keywords = _parse_list(os.getenv("ACTIONS_POSITIVE_KEYWORDS"))
    if positive_keywords:
        settings["positive_keywords"] = positive_keywords

    allow_sources = _parse_list(os.getenv("ACTIONS_ALLOW_SOURCES"))
    if allow_sources:
        settings["allow_sources"] = allow_sources

    allow_domains = _parse_list(os.getenv("ACTIONS_ALLOW_DOMAINS"))
    if allow_domains:
        settings["allow_domains"] = allow_domains

    deny_domains = _parse_list(os.getenv("ACTIONS_DENY_DOMAINS"))
    if deny_domains:
        settings["deny_domains"] = deny_domains

    allow_keywords = _parse_list(os.getenv("ACTIONS_ALLOW_KEYWORDS"))
    if allow_keywords:
        settings["allow_keywords"] = allow_keywords

    deny_keywords = _parse_list(os.getenv("ACTIONS_DENY_KEYWORDS"))
    if deny_keywords:
        settings["deny_keywords"] = deny_keywords

    max_items = _parse_int(os.getenv("ACTIONS_MAX_ITEMS"))
    if max_items is not None:
        settings["max_items"] = max_items

    if _parse_bool(os.getenv("ACTIONS_HIDE_SOURCES")):
        settings["hide_sources"] = True

    if _parse_bool(os.getenv("ACTIONS_ENABLE_X_TRENDS")):
        settings["enable_x_trends"] = True

    x_woeid = _parse_int(os.getenv("ACTIONS_X_WOEID"))
    if x_woeid is not None:
        settings["x_woeid"] = x_woeid

    if _parse_bool(os.getenv("ACTIONS_INCLUDE_ARTICLE_URL")):
        settings["include_article_url"] = True

    return {
        "id": 0,
        "name": name,
        "timezone": timezone,
        "settings": settings,
    }


def build_actions_deliveries():
    deliveries = []

    feishu_webhook = os.getenv("FEISHU_WEBHOOK_URL")
    if feishu_webhook:
        deliveries.append({
            "channel_type": "feishu_webhook",
            "channel_config": {
                "webhook_url": feishu_webhook,
                "msg_format": os.getenv("FEISHU_MSG_FORMAT", "text"),
            },
        })

    wecom_webhook = os.getenv("WECOM_WEBHOOK_URL")
    if wecom_webhook:
        deliveries.append({
            "channel_type": "wecom_webhook",
            "channel_config": {
                "webhook_url": wecom_webhook,
                "msgtype": os.getenv("WECOM_WEBHOOK_MSGTYPE", "markdown"),
            },
        })

    corpid = os.getenv("WECOM_CORPID")
    corpsecret = os.getenv("WECOM_CORPSECRET")
    agentid = _parse_int(os.getenv("WECOM_AGENTID"))
    if corpid and corpsecret and agentid:
        deliveries.append({
            "channel_type": "wecom_app",
            "channel_config": {
                "corpid": corpid,
                "corpsecret": corpsecret,
                "agentid": agentid,
                "touser": os.getenv("WECOM_TOUSER", ""),
                "toparty": os.getenv("WECOM_TOPARTY", ""),
                "totag": os.getenv("WECOM_TOTAG", ""),
                "msgtype": os.getenv("WECOM_MSGTYPE", "markdown"),
            },
        })

    smtp_host = os.getenv("SMTP_HOST")
    smtp_from = os.getenv("SMTP_FROM")
    smtp_to = _parse_list(os.getenv("SMTP_TO"))
    if smtp_host and smtp_from and smtp_to:
        deliveries.append({
            "channel_type": "email_smtp",
            "channel_config": {
                "smtp_host": smtp_host,
                "smtp_port": _parse_int(os.getenv("SMTP_PORT"), 587),
                "smtp_user": os.getenv("SMTP_USER", ""),
                "smtp_pass": os.getenv("SMTP_PASS", ""),
                "from": smtp_from,
                "to": smtp_to,
                "use_tls": _parse_bool(os.getenv("SMTP_USE_TLS"), True),
            },
        })

    oa_appid = os.getenv("WECHAT_OA_APPID")
    oa_secret = os.getenv("WECHAT_OA_APPSECRET")
    if oa_appid and oa_secret:
        deliveries.append({
            "channel_type": "wechat_oa_publish",
            "channel_config": {
                "appid": oa_appid,
                "appsecret": oa_secret,
                "author": os.getenv("WECHAT_OA_AUTHOR", "AI Digest"),
                "title_prefix": os.getenv("WECHAT_OA_TITLE_PREFIX", "AI 进展早报/晚报"),
                "thumb_media_id": os.getenv("WECHAT_OA_THUMB_MEDIA_ID", ""),
                "cover_image_path": os.getenv("WECHAT_OA_COVER_IMAGE_PATH", ""),
                "need_open_comment": _parse_int(os.getenv("WECHAT_OA_NEED_OPEN_COMMENT"), 0),
                "only_fans_can_comment": _parse_int(os.getenv("WECHAT_OA_ONLY_FANS_CAN_COMMENT"), 0),
            },
        })

    if not deliveries:
        logger.warning("No delivery channels configured for actions mode.")

    return deliveries
