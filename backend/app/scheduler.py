import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings
from app.database import SessionLocal
from app.services.reminder import process_due_reminders

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def _tick():
    db = SessionLocal()
    try:
        sent = await process_due_reminders(db)
        if sent:
            logger.info("Reminder tick: sent %d email(s)", sent)
    finally:
        db.close()


def start_scheduler():
    scheduler.add_job(
        _tick,
        "interval",
        seconds=settings.reminder_check_interval_seconds,
        id="reminder_tick",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "Reminder scheduler started (checking every %ss)",
        settings.reminder_check_interval_seconds,
    )
