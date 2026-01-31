import logging
import smtplib
from email.message import EmailMessage

from .base import SendResult

logger = logging.getLogger(__name__)


def send(delivery, digest):
    config = delivery.get("channel_config", {})
    msg = EmailMessage()
    msg["Subject"] = f"AI 进展早报/晚报 - {digest.get('date', '')}"
    msg["From"] = config.get("from")
    msg["To"] = ", ".join(config.get("to", []))
    msg.set_content(digest.get("message_text", ""))

    try:
        smtp_host = config.get("smtp_host")
        smtp_port = int(config.get("smtp_port", 587))
        use_tls = bool(config.get("use_tls", True))
        server = smtplib.SMTP(smtp_host, smtp_port, timeout=20)
        if use_tls:
            server.starttls()
        if config.get("smtp_user"):
            server.login(config.get("smtp_user"), config.get("smtp_pass"))
        server.send_message(msg)
        server.quit()
        return SendResult(status="sent")
    except Exception as exc:
        logger.warning("SMTP send failed: %s", exc)
        return SendResult(status="failed", error=str(exc))
