import argparse
import json
from datetime import datetime

from .config import TZ_DEFAULT
from .db import get_conn, init_db, add_subscriber, add_delivery, list_subscribers, list_deliveries, get_delivery
from .pipeline import run_for_all
from .notify import feishu_webhook, wecom_webhook, wecom_app, email_smtp, wechat_oa_publish


def _load_json_arg(json_str, json_file):
    if json_str:
        return json.loads(json_str)
    if json_file:
        with open(json_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _format_delivery(row):
    delivery = dict(row)
    delivery["channel_config"] = json.loads(delivery.get("channel_config_json") or "{}")
    return delivery


def _send_test(delivery, conn):
    digest = {
        "title": "AI Digest 测试",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "period": "AM",
        "markdown": "# AI Digest 测试\n\n这是一条测试消息。\n",
        "message_text": "AI Digest 测试\n这是一条测试消息。",
    }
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
    raise ValueError("Unsupported channel")


def main():
    parser = argparse.ArgumentParser(description="Admin CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub_init = sub.add_parser("init-db")

    sub_add_sub = sub.add_parser("add-subscriber")
    sub_add_sub.add_argument("--name", required=True)
    sub_add_sub.add_argument("--timezone", default=TZ_DEFAULT)
    sub_add_sub.add_argument("--inactive", action="store_true")
    sub_add_sub.add_argument("--settings-json")
    sub_add_sub.add_argument("--settings-file")

    sub_add_del = sub.add_parser("add-delivery")
    sub_add_del.add_argument("--subscriber-id", type=int, required=True)
    sub_add_del.add_argument("--channel-type", required=True)
    sub_add_del.add_argument("--inactive", action="store_true")
    sub_add_del.add_argument("--config-json")
    sub_add_del.add_argument("--config-file")

    sub_list_sub = sub.add_parser("list-subscribers")
    sub_list_del = sub.add_parser("list-deliveries")
    sub_list_del.add_argument("--subscriber-id", type=int)

    sub_test = sub.add_parser("test-delivery")
    sub_test.add_argument("--delivery-id", type=int, required=True)

    sub_run = sub.add_parser("run-now")
    sub_run.add_argument("--period", choices=["AM", "PM"], default="AM")
    sub_run.add_argument("--subscriber-id", type=int)

    args = parser.parse_args()
    conn = get_conn()
    init_db(conn)

    if args.cmd == "init-db":
        print("DB initialized")
        return
    if args.cmd == "add-subscriber":
        settings = _load_json_arg(args.settings_json, args.settings_file)
        active = 0 if args.inactive else 1
        sub_id = add_subscriber(conn, args.name, args.timezone, active=active, settings=settings)
        print(f"subscriber_id={sub_id}")
        return
    if args.cmd == "add-delivery":
        config = _load_json_arg(args.config_json, args.config_file)
        active = 0 if args.inactive else 1
        del_id = add_delivery(conn, args.subscriber_id, args.channel_type, config, active=active)
        print(f"delivery_id={del_id}")
        return
    if args.cmd == "list-subscribers":
        for row in list_subscribers(conn):
            print(dict(row))
        return
    if args.cmd == "list-deliveries":
        for row in list_deliveries(conn, subscriber_id=args.subscriber_id):
            print(dict(row))
        return
    if args.cmd == "test-delivery":
        row = get_delivery(conn, args.delivery_id)
        if not row:
            print("delivery not found")
            return
        delivery = _format_delivery(row)
        res = _send_test(delivery, conn)
        print(res)
        return
    if args.cmd == "run-now":
        run_for_all(args.period, subscriber_id=args.subscriber_id, run_at=datetime.now())
        return


if __name__ == "__main__":
    main()
