"""
Sends the "have you completed this task?" reminder emails via SMTP,
with two links (Yes Completed / Still Working) pointing at the backend's
public confirm endpoint. Clicking either link requires no login.
"""
import logging
from email.message import EmailMessage

import aiosmtplib

from app.config import settings
from app.services.security import make_confirm_token

logger = logging.getLogger(__name__)


def _build_email_html(owner: str, task_title: str, deadline: str, yes_url: str, no_url: str) -> str:
    deadline_line = f"<p><strong>Deadline:</strong> {deadline}</p>" if deadline else ""
    return f"""
    <div style="font-family: Arial, sans-serif; max-width: 480px; margin: auto; padding: 24px; border: 1px solid #e5e7eb; border-radius: 12px;">
        <h2 style="color:#111827;">Task Update Reminder</h2>
        <p>Hello {owner},</p>
        <p>Your assigned task is:</p>
        <p style="font-size:16px; font-weight:600; color:#111827;">{task_title}</p>
        {deadline_line}
        <p>Have you completed this task?</p>
        <div style="margin-top:20px;">
            <a href="{yes_url}" style="display:inline-block; background:#16a34a; color:white; padding:10px 18px; border-radius:8px; text-decoration:none; margin-right:10px; font-weight:600;">
                &#9989; Yes, Completed
            </a>
            <a href="{no_url}" style="display:inline-block; background:#dc2626; color:white; padding:10px 18px; border-radius:8px; text-decoration:none; font-weight:600;">
                &#10060; Still Working
            </a>
        </div>
        <p style="margin-top:24px; font-size:12px; color:#6b7280;">
            Sent automatically by your Meeting Follow-up Agent.
        </p>
    </div>
    """


async def send_task_reminder_email(task) -> None:
    """
    Sends a reminder email for a single Task ORM object. Requires SMTP_* env
    vars to be configured; raises RuntimeError otherwise so the caller can
    log/skip cleanly instead of silently failing.
    """
    if not settings.smtp_host or not settings.smtp_username or not settings.smtp_password:
        raise RuntimeError(
            "SMTP is not configured. Set SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD in backend/.env."
        )

    if not task.email:
        raise RuntimeError(f"Task {task.id} has no assignee email address; cannot send reminder.")

    yes_token = make_confirm_token(task.id, "yes")
    no_token = make_confirm_token(task.id, "no")
    yes_url = f"{settings.backend_base_url}/api/confirm?token={yes_token}"
    no_url = f"{settings.backend_base_url}/api/confirm?token={no_token}"

    message = EmailMessage()
    message["From"] = f"{settings.smtp_from_name} <{settings.smtp_username}>"
    message["To"] = task.email
    message["Subject"] = "Task Update Reminder"
    html_body = _build_email_html(task.owner, task.task, task.deadline or "", yes_url, no_url)
    message.set_content(
        f"Hello {task.owner},\n\nYour assigned task is: {task.task}\n"
        f"Have you completed this task?\n\nYes: {yes_url}\nStill working: {no_url}"
    )
    message.add_alternative(html_body, subtype="html")

    await aiosmtplib.send(
        message,
        hostname=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_username,
        password=settings.smtp_password,
        start_tls=True,
    )
    logger.info("Sent reminder email to %s for task %s", task.email, task.id)
