"""
Core reminder lifecycle logic, used both by the API (when a task is created/
edited) and by the background scheduler (app/scheduler.py).

Task lifecycle:
    PENDING -> (reminder sent) -> REMINDER_SENT -> (user clicks "Yes") -> COMPLETED
                                              \\-> (user clicks "No" / no reply) -> next reminder scheduled -> REMINDER_SENT
"""
import logging
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import Task, TaskStatus
from app.services.email_service import send_task_reminder_email

logger = logging.getLogger(__name__)


def schedule_first_reminder(task: Task) -> None:
    """Called when a task is created (or its interval is edited) to set next_reminder_at."""
    if task.status == TaskStatus.COMPLETED:
        task.next_reminder_at = None
        return
    if task.reminder_interval_minutes is None:
        # Defensive fallback: the DB column default (120) only applies once a
        # row is flushed/committed, so a Task object built in Python but not
        # yet saved can still have this attribute as None. Never let a None
        # here crash the timedelta() call below.
        task.reminder_interval_minutes = 120
    task.next_reminder_at = datetime.utcnow() + timedelta(minutes=task.reminder_interval_minutes)


async def process_due_reminders(db: Session) -> int:
    """
    Finds all tasks whose next_reminder_at has passed and are not yet
    completed, sends the reminder email, and reschedules the next one.
    Returns the number of reminders sent.
    """
    now = datetime.utcnow()
    due_tasks = (
        db.query(Task)
        .filter(
            Task.status != TaskStatus.COMPLETED,
            Task.email.isnot(None),
            Task.email != "",
            Task.next_reminder_at.isnot(None),
            Task.next_reminder_at <= now,
        )
        .all()
    )

    sent_count = 0
    for task in due_tasks:
        try:
            await send_task_reminder_email(task)
            task.status = TaskStatus.REMINDER_SENT
            task.last_reminder_sent_at = now
            task.reminders_sent_count = (task.reminders_sent_count or 0) + 1
            task.next_reminder_at = now + timedelta(minutes=task.reminder_interval_minutes)
            sent_count += 1
        except Exception as e:
            logger.error("Failed to send reminder for task %s: %s", task.id, e)
            # Push next attempt back by 10 minutes so a transient SMTP error
            # doesn't spam retries every scheduler tick.
            task.next_reminder_at = now + timedelta(minutes=10)

    db.commit()
    return sent_count


def mark_completed(task: Task) -> None:
    task.status = TaskStatus.COMPLETED
    task.completed_at = datetime.utcnow()
    task.next_reminder_at = None


def mark_still_working(task: Task) -> None:
    task.status = TaskStatus.WAITING_FOR_REPLY
    task.next_reminder_at = datetime.utcnow() + timedelta(minutes=task.reminder_interval_minutes)
