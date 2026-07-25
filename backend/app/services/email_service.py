"""
Sends the "have you completed this task?" reminder emails via Brevo's
transactional email HTTP API — deliberately NOT raw SMTP.

Why: most free-tier hosts (Render included, as of Sept 2025) block all
outbound traffic on SMTP ports 25/465/587 to stop free accounts being used
for spam. That block happens at the network level before your credentials
are even checked, so no SMTP username/password fix can work around it — the
connection just times out. Brevo's API is a normal HTTPS POST (port 443,
never blocked), so it sidesteps the problem entirely.

Brevo also only requires verifying a single sender email address (Settings →
Senders & IP → Senders tab in their dashboard) — unlike Resend/SendGrid,
which effectively require you to own and verify a custom domain for
anything beyond sending test emails to yourself. That makes Brevo the
better fit for a hackathon/MVP project with no domain.
"""
import logging

import httpx

from app.config import settings
from app.services.security import make_confirm_token

logger = logging.getLogger(__name__)

BREVO_SEND_URL = "https://api.brevo.com/v3/smtp/email"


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
    Sends a reminder email for a single Task ORM object via Brevo's HTTP API.
    Requires BREVO_API_KEY and BREVO_SENDER_EMAIL to be configured; raises
    RuntimeError otherwise so the caller can log/skip cleanly.
    """
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        raise RuntimeError(
            "Brevo is not configured. Set BREVO_API_KEY and BREVO_SENDER_EMAIL in "
            "backend/.env (see README for how to get a free Brevo account + verified sender)."
        )

    if not task.email:
        raise RuntimeError(f"Task {task.id} has no assignee email address; cannot send reminder.")

    yes_token = make_confirm_token(task.id, "yes")
    no_token = make_confirm_token(task.id, "no")
    yes_url = f"{settings.backend_base_url}/api/confirm?token={yes_token}"
    no_url = f"{settings.backend_base_url}/api/confirm?token={no_token}"

    html_body = _build_email_html(task.owner, task.task, task.deadline or "", yes_url, no_url)

    payload = {
        "sender": {"name": settings.brevo_sender_name, "email": settings.brevo_sender_email},
        "to": [{"email": task.email, "name": task.owner}],
        "subject": "Task Update Reminder",
        "htmlContent": html_body,
        "textContent": (
            f"Hello {task.owner},\n\nYour assigned task is: {task.task}\n"
            f"Have you completed this task?\n\nYes: {yes_url}\nStill working: {no_url}"
        ),
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            BREVO_SEND_URL,
            json=payload,
            headers={
                "accept": "application/json",
                "api-key": settings.brevo_api_key,
                "content-type": "application/json",
            },
        )

    if response.status_code >= 300:
        raise RuntimeError(f"Brevo API error {response.status_code}: {response.text}")

    logger.info("Sent reminder email to %s for task %s via Brevo", task.email, task.id)
