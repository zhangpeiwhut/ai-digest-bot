import argparse
from datetime import datetime
from zoneinfo import ZoneInfo

from .config import TZ_DEFAULT
from .actions_mode import build_actions_subscriber, build_actions_deliveries
from .pipeline import run_for_all, run_for_subscriber_config
from .scheduler import start as start_scheduler
from .utils import setup_logging


def _resolve_period(period, tz):
    if period:
        return period
    hour = datetime.now(tz).hour
    return "AM" if hour < 12 else "PM"


def main():
    setup_logging()
    parser = argparse.ArgumentParser(description="AI Progress Digest")
    parser.add_argument("--mode", choices=["selfhost", "once", "actions"], required=True)
    parser.add_argument("--period", choices=["AM", "PM"], default=None)
    parser.add_argument("--subscriber-id", type=int, default=None)
    args = parser.parse_args()

    tz = ZoneInfo(TZ_DEFAULT)
    if args.mode == "selfhost":
        start_scheduler()
        return

    period = _resolve_period(args.period, tz)
    if args.mode == "actions":
        subscriber = build_actions_subscriber()
        deliveries = build_actions_deliveries()
        run_for_subscriber_config(subscriber, deliveries, period, datetime.now(tz))
        return

    run_for_all(period, subscriber_id=args.subscriber_id, run_at=datetime.now(tz))


if __name__ == "__main__":
    main()
