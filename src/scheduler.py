import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from .pipeline import run_for_all

logger = logging.getLogger(__name__)


def start():
    tz = ZoneInfo("Asia/Shanghai")
    scheduler = BlockingScheduler(timezone=tz)

    scheduler.add_job(lambda: run_for_all("AM", run_at=datetime.now(tz)), CronTrigger(hour=8, minute=0))
    scheduler.add_job(lambda: run_for_all("PM", run_at=datetime.now(tz)), CronTrigger(hour=20, minute=0))

    logger.info("Scheduler started")
    scheduler.start()
